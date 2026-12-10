"""Read an ID-only manifest and emit unscored per-host blind-search receipts."""
import argparse
import hashlib
import json
from pathlib import Path


def load_targets(path):
    data = path.read_bytes()
    spec = json.loads(data)
    if set(spec) != {"targets", "benchmark_sha256"}:
        raise ValueError("Search manifest must contain only target IDs and the benchmark digest")
    targets = []
    for target in spec["targets"]:
        if set(target) != {"mission", "archive_id"}:
            raise ValueError("Unexpected field in blind search target")
        mission, archive_id = target["mission"], target["archive_id"]
        if mission not in ("Kepler", "TESS") or type(archive_id) is not int or archive_id <= 0:
            raise ValueError("Invalid mission/archive ID")
        targets.append((mission, archive_id))
    if len(targets) != len(set(targets)):
        raise ValueError("Duplicate target")
    return targets, hashlib.sha256(data).hexdigest()


def read_manifest_target(mission, archive_id, tess_keys):
    if mission == "Kepler":
        from src.kepler_stream import long_cadence_keys, read_quarter

        keys = long_cadence_keys(archive_id)
        for key in keys:
            yield key, read_quarter(key)
    else:
        from src.tess_stream import read_qlp_sector, read_sector

        for key in tess_keys.get(str(archive_id), []):
            yield key, (read_qlp_sector if key.startswith("mast/hlsp/qlp/") else read_sector)(key)


def scan_target(mission, archive_id, tess_keys, periodic=False):
    import numpy as np
    from src.isolated_dips import find_dips

    segments = []
    series = []
    for key, lc in read_manifest_target(mission, archive_id, tess_keys):
        if int(lc.meta["TARGETID"]) != archive_id:
            raise ValueError(f"Target ID mismatch: {key}")
        t, f = lc.time.value, lc.flux.value
        keep = np.isfinite(t) & np.isfinite(f)
        t, f = t[keep], f[keep]
        if periodic:
            series.append((t, f))
        # A consistent long-cadence grid bounds the single-dip pass on 2-min products.
        if mission == "TESS" and len(t) > 1 and np.median(np.diff(t)) < 0.02:
            lc = lc.bin(time_bin_size=0.0208333333333)
        t_dip, f_dip = lc.time.value, lc.flux.value
        segments.append({"key": key, "time_format": lc.time.format,
                         **find_dips(t_dip, f_dip)})
    if not segments:
        raise ValueError(f"No segments for {mission} {archive_id}")
    out = {"mission": mission, "archive_id": archive_id, "segments": segments}
    if periodic:
        out["periodic"] = periodic_pass(series)
    return out


def periodic_pass(series):
    """Use Wotan and TLS for the periodic pass; preserve observation gaps."""
    import numpy as np
    from transitleastsquares import transitleastsquares
    from wotan import flatten
    from importlib.metadata import version

    arrays = []
    for t, f in series:
        if len(t) < 30:
            continue
        flat = flatten(t, f, method="biweight", window_length=3., break_tolerance=.5)
        keep = np.isfinite(flat) & (flat > 0)
        arrays.append(np.column_stack((t[keep], flat[keep])))
    if not arrays:
        raise ValueError("No usable data for the periodic pass")
    t, f = np.concatenate(arrays).T
    t, keep = np.unique(t, return_index=True)
    f = f[keep]
    settings = {"period_min":30, "period_max":700, "n_transits_min":2, "use_threads":1}
    r = transitleastsquares(t, f).power(**settings, show_progress_bar=False, verbose=False)
    p, epoch, duration = float(r.period), float(r.T0), float(r.duration)
    if not all(np.isfinite(x) for x in (p,epoch,duration)) or p <= 0:
        return {"cadences":len(t),"settings":settings,"best_peak":None}
    epochs = epoch + p*np.arange(np.ceil((t[0]-epoch)/p), np.floor((t[-1]-epoch)/p)+1)
    windows = [int(np.count_nonzero(abs(t-e)<=duration/2)) for e in epochs]
    return {"cadences":len(t),"settings":settings,
            "versions":{x:version(x) for x in ("wotan","transitleastsquares")},
            "best_peak":{"period_days":p,"epoch":epoch,"duration_days":duration,
                         "sde":float(r.SDE) if np.isfinite(r.SDE) else None,
                         "windows":[{"epoch":float(e),"cadences":n} for e,n in zip(epochs,windows)]}}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("--target-index", type=int, required=True, help="Scan one target by zero-based manifest order")
    p.add_argument("--tess-keys", type=Path, help="Mapping from TIC to selected S3 object keys")
    p.add_argument("--periodic", action="store_true")
    args = p.parse_args()
    targets, digest = load_targets(args.manifest)
    if not 0 <= args.target_index < len(targets):
        p.error("target index outside manifest")
    products = json.loads(args.tess_keys.read_text()) if args.tess_keys else {}
    receipt = scan_target(*targets[args.target_index], products, periodic=args.periodic)
    print(json.dumps({"search_manifest_sha256": digest, "search_scope":"development pilot; unscored", **receipt},
                     allow_nan=False, indent=2))
