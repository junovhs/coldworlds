"""P1-CTRL-01: blind search of the frozen control hosts, sealed, then scored.

Two stages that never share inputs:

  search  reads only the ID manifest (mission + archive ID), streams every
          public light curve for each host, runs Nuance (isolated dips) and
          iterative Wotan+TLS (periodic), and writes one receipt per host plus
          a sealed index of SHA-256 digests. It never opens the benchmark.
  score   verifies the seal, then opens controls/benchmark_v1.json for the
          first time and scores each of the 20 controls.

Settings below are v1 candidates; they freeze when the Week-1 gate passes.
"""
import argparse
import hashlib
import json
import os
import sys
import time
from concurrent.futures import as_completed
from pathlib import Path

TLS_ITERATIONS = 6          # search, mask the best signal's transits, search again ...
                            # ... stopping at the first pass below TLS_SDE_MIN (attempt 2)
WOTAN_WINDOW_DAYS = 3.0     # v1 biweight window. CAL-26 probe: 1.5 d lifts red-noise misses; a change needs a bench attempt
TLS_SDE_MIN = 12.0          # READY-01: SDE 7 let 55/58 flipped (pure-noise) stars through; 12 + transit_consistency let 0/66
TLS_BIN_DAYS = 0.0208333    # 30-min grid for the periodic pass (all controls > 3.5 h)
DIP_SNR_MIN = 7.1           # single-dip credit threshold, fixed before first scoring
GAP_SPLIT_DAYS = 0.5        # data intervals are split at gaps longer than this
COVERED_MIN_CADENCES = 3    # a transit counts as observed with >= 3 binned samples in-window


def _digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _bin(t, f, width):
    import numpy as np
    if len(t) < 2 or np.median(np.diff(t)) >= width * 0.9:
        return t, f
    idx = np.floor((t - t[0]) / width).astype(int)
    edges = np.flatnonzero(np.diff(idx)) + 1
    tb = np.array([c.mean() for c in np.split(t, edges)])
    fb = np.array([c.mean() for c in np.split(f, edges)])
    return tb, fb


def _intervals(t):
    import numpy as np
    if len(t) == 0:
        return []
    breaks = np.flatnonzero(np.diff(t) > GAP_SPLIT_DAYS)
    starts = np.r_[t[0], t[breaks + 1]]
    ends = np.r_[t[breaks], t[-1]]
    return [[round(float(a), 5), round(float(b), 5)] for a, b in zip(starts, ends)]


def _vetting_fields(r):
    """Free TLS diagnostics kept so vetting never needs a re-search (odd/even, per-transit depths)."""
    import numpy as np

    def clean(x):
        x = np.atleast_1d(np.asarray(x, float))
        return [None if not np.isfinite(v) else round(float(v), 7) for v in x]
    out = {}
    for k in ("snr", "FAP", "odd_even_mismatch", "transit_count", "distinct_transit_count",
              "empty_transit_count", "rp_rs", "snr_pink_per_transit"):
        v = getattr(r, k, None)
        if v is not None:
            out[k] = clean(v) if np.ndim(v) else clean(v)[0]
    for k in ("depth_mean_odd", "depth_mean_even", "transit_depths", "snr_per_transit"):
        v = getattr(r, k, None)
        if v is not None:
            out[k] = clean(v)
    return out


def wotan_window():
    """Detrending window in days: v1's 3.0 unless COLDWORLDS_WOTAN_WINDOW is set (CAL-26 experiments only).
    Every receipt records the value used, so a run with a non-default window can never pass for v1."""
    return float(os.environ.get("COLDWORLDS_WOTAN_WINDOW", WOTAN_WINDOW_DAYS))


def periodic_search(t, f, *, max_passes=TLS_ITERATIONS):
    """Iterative TLS on a flattened, binned, gap-preserving light curve."""
    import numpy as np
    from transitleastsquares import transit_mask, transitleastsquares
    from importlib.metadata import version

    peaks = []
    keep = np.ones(len(t), bool)
    for i in range(max_passes):
        tt, ff = t[keep], f[keep]
        if len(tt) < 100:
            break
        r = transitleastsquares(tt, ff).power(
            period_min=30, period_max=1000, n_transits_min=2, use_threads=1,
            show_progress_bar=False, verbose=False)
        p, t0, dur = float(r.period), float(r.T0), float(r.duration)
        if not all(np.isfinite(x) for x in (p, t0, dur)) or p <= 0:
            break
        epochs = t0 + p * np.arange(np.ceil((t[0] - t0) / p), np.floor((t[-1] - t0) / p) + 1)
        windows = [{"epoch": float(e), "cadences": int(np.count_nonzero(abs(tt - e) <= dur / 2))}
                   for e in epochs]
        sde = float(r.SDE) if np.isfinite(r.SDE) else None
        peaks.append({"iteration": i, "period_days": p, "epoch": t0, "duration_days": dur,
                      "depth": float(r.depth) if np.isfinite(r.depth) else None,
                      "sde": sde, "windows": windows, "vetting": _vetting_fields(r)})
        keep &= ~transit_mask(t, p, 2 * dur, t0)
        if sde is None or sde < TLS_SDE_MIN:
            break
    return {"cadences": int(len(t)),
            "settings": {"iterations": max_passes, "stop_below_sde": TLS_SDE_MIN, "period_days": [30, 1000], "n_transits_min": 2,
                         "bin_days": TLS_BIN_DAYS, "wotan": {"method": "biweight", "window_length": wotan_window(),
                                                             "break_tolerance": 0.5},
                         "mask_width": "2x duration"},
            "versions": {x: version(x) for x in ("wotan", "transitleastsquares", "lightkurve")},
            "peaks": peaks}


def search_host(mission, archive_id, tess_keys, inject=None, mask=None):
    """inject: optional truth dict from src.injection.plan (multiplied into normalized flux).
    mask: optional src.known_mask.load_entries result; catalogued KOI transits are dropped from raw cadences
    before binning (PIPE-04) and the receipt records what was masked."""
    import numpy as np
    from wotan import flatten
    from src.blind_search import read_manifest_target
    from src.isolated_dips import find_dips

    from src.known_mask import Tally
    started = time.time()
    tally = Tally(mask)
    segments, flat_t, flat_f, errors = [], [], [], []
    time_format = None
    for key, lc in read_manifest_target(mission, archive_id, tess_keys):
        if int(lc.meta["TARGETID"]) != archive_id:
            raise ValueError(f"Target ID mismatch: {key}")
        time_format = lc.time.format
        t, f = np.asarray(lc.time.value, float), np.asarray(lc.flux.value, float)
        ok = np.isfinite(t) & np.isfinite(f) & (f > 0)
        t, f = t[ok], f[ok]
        order = np.argsort(t)
        t, f = t[order], f[order]
        t, u = np.unique(t, return_index=True)
        f = f[u]
        t, f = tally.apply(t, f)
        if len(t) < 30:
            continue
        f = f / np.median(f)
        if inject is not None:
            from src.injection import model
            f = f * model(t, inject)
        tb, fb = _bin(t, f, TLS_BIN_DAYS)
        seg = {"key": key, "cadences": int(len(t)), "binned": int(len(tb))}
        try:
            seg.update(find_dips(tb, fb))
        except Exception as exc:  # one bad segment must not sink the host
            seg["dip_error"] = repr(exc)
            errors.append(key)
        segments.append(seg)
        flat = flatten(tb, fb, method="biweight", window_length=wotan_window(), break_tolerance=0.5)
        k = np.isfinite(flat) & (flat > 0)
        flat_t.append(tb[k]); flat_f.append(flat[k])
    if not segments:
        raise ValueError(f"No usable segments for {mission} {archive_id}")
    t = np.concatenate(flat_t); f = np.concatenate(flat_f)
    order = np.argsort(t); t, f = t[order], f[order]
    t, u = np.unique(t, return_index=True); f = f[u]
    return {"mission": mission, "archive_id": archive_id, "time_format": time_format,
            "coverage": _intervals(t), "segments": segments, "segment_errors": errors,
            "periodic": periodic_search(t, f), "runtime_s": round(time.time() - started, 1),
            **({"known_mask": tally.receipt()} if mask else {})}


def _write_receipt(mission, archive_id, tess_keys, out, known_mask=None, keep=()):
    mask = None
    if known_mask and mission == "Kepler":
        from src.known_mask import load_entries
        mask = load_entries(known_mask, archive_id, keep_names=keep)
    receipt = search_host(mission, archive_id, tess_keys, mask=mask)
    path = Path(out) / f"{mission.lower()}-{archive_id}.json"
    path.write_text(json.dumps(receipt, allow_nan=False, indent=1))
    return receipt["runtime_s"]


def _run_host_subprocess(mission, archive_id, tess_keys_path, out, known_mask=None, keep=()):
    """One host per fresh interpreter: a crash (JAX/threads after fork) cannot sink the batch."""
    import subprocess
    env = {**os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "PYTHONWARNINGS": "ignore",
           "XLA_FLAGS": "--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=1"}
    cmd = [sys.executable, "-m", "src.control_bench", "host", mission, str(archive_id),
           "--tess-keys", str(tess_keys_path), "--out", str(out)]
    if known_mask:
        cmd += ["--known-mask", str(known_mask)] + [x for k in keep for x in ("--keep-koi", k)]
    for _ in range(2):  # one retry: archive SSL resets and rare native crashes are transient
        r = subprocess.run(cmd, env=env, capture_output=True, text=True)
        if r.returncode == 0:
            break
    if r.returncode != 0:
        tail = [l for l in r.stderr.strip().splitlines() if "arn" not in l][-3:]
        raise RuntimeError(f"exit {r.returncode}: {' | '.join(tail)}")
    return float(r.stdout.strip() or 0)


def run_search(manifest, tess_keys_path, out, workers, known_mask=None, keep_map=None):
    """known_mask/keep_map: PIPE-04 masking (every catalogued KOI except keep_map[str(archive_id)])."""
    from concurrent.futures import ThreadPoolExecutor
    from src.blind_search import load_targets

    targets, manifest_sha = load_targets(manifest)
    out.mkdir(parents=True, exist_ok=True)
    todo = [(m, a) for m, a in targets if not (out / f"{m.lower()}-{a}.json").exists()]
    failures = {}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = {pool.submit(_run_host_subprocess, m, a, tess_keys_path, out, known_mask,
                           (keep_map or {}).get(str(a), [])): (m, a) for m, a in todo}
        for fut in as_completed(futs):
            m, a = futs[fut]
            try:
                print(f"done {m} {a} in {fut.result():.0f}s", flush=True)
            except Exception as exc:
                failures[f"{m}-{a}"] = str(exc)
                print(f"FAILED {m} {a}: {exc}", file=sys.stderr, flush=True)
    receipts = sorted(p for p in out.glob("*.json") if p.name != "sealed.json")
    seal = {"search_manifest_sha256": manifest_sha, "tess_keys_sha256": _digest(tess_keys_path),
            "sealed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "receipts": {p.name: _digest(p) for p in receipts}, "failures": failures,
            **({"known_mask_sha256": _digest(known_mask), "keep_map": keep_map or {}} if known_mask else {})}
    (out / "sealed.json").write_text(json.dumps(seal, indent=1))
    return seal


# ---------------------------------------------------------------- scoring ---

def predicted_transits(row, time_format, t_lo, t_hi):
    import numpy as np
    from src.blind_score import TIME_ZERO_BJD
    base = TIME_ZERO_BJD[time_format]
    p, t0 = row["pl_orbper_days"], row["pl_tranmid_bjd"] - base
    n = np.arange(np.ceil((t_lo - t0) / p), np.floor((t_hi - t0) / p) + 1)
    return t0 + p * n


def covered(epoch, coverage, half_window):
    return any(a - half_window <= epoch <= b + half_window and min(b, epoch + half_window) - max(a, epoch - half_window) > 0
               for a, b in coverage)


def score_control(row, receipt):
    from src.blind_score import orbit_match

    fmt = receipt["time_format"]
    cov = receipt["coverage"]
    half = row["pl_trandur_hr"] / 48.
    lo, hi = cov[0][0], cov[-1][1]
    expected = [float(e) for e in predicted_transits(row, fmt, lo, hi)]
    observed = [e for e in expected if covered(e, cov, half)]
    out = {"pl_name": row["pl_name"], "host": f"{receipt['mission']} {receipt['archive_id']}",
           "transits_in_baseline": len(expected), "transits_observed": len(observed),
           "periodic_match": None, "dip_matches": []}
    from src.transit_consistency import passes
    for peak in receipt["periodic"]["peaks"]:
        if peak["sde"] is None or peak["sde"] < TLS_SDE_MIN:
            break  # the search stops at the first pass below threshold; later passes never run
        if not passes(peak, min_sde=TLS_SDE_MIN):
            continue
        m = orbit_match(peak, row["pl_tranmid_bjd"], row["pl_orbper_days"], row["pl_trandur_hr"], fmt)
        if m["orbit_match"]:
            out["periodic_match"] = {"iteration": peak["iteration"], "sde": peak["sde"], **m}
            break
    tol = max(half, 0.25)
    for seg in receipt["segments"]:
        for ev in seg.get("events", []):
            if ev["snr"] < DIP_SNR_MIN:
                continue
            near = [e for e in observed if abs(ev["epoch"] - e) <= tol]
            if near:
                out["dip_matches"].append({"epoch": ev["epoch"], "snr": ev["snr"], "expected_epoch": near[0]})
    distinct = len({d["expected_epoch"] for d in out["dip_matches"]})  # two dips at one transit are one transit
    if out["periodic_match"]:
        out["recovered_by"] = "periodic"
    elif len(observed) < 2 and out["dip_matches"]:
        out["recovered_by"] = "single_dip"   # TLS cannot see < 2 transits by construction
    elif len(observed) >= 2 and distinct >= 2:
        out["recovered_by"] = "paired_dips"
    else:
        out["recovered_by"] = None
    out["recovered"] = out["recovered_by"] is not None
    return out


def run_score(bench_path, receipts_dir, inputs_path, targets_path):
    seal = json.loads((receipts_dir / "sealed.json").read_text())
    if seal.get("search_manifest_sha256") != _digest(inputs_path):
        raise ValueError("Seal was not made from this search manifest")
    for name, sha in seal["receipts"].items():
        if _digest(receipts_dir / name) != sha:
            raise ValueError(f"Receipt {name} changed after sealing")
    unsealed = sorted(p.name for p in receipts_dir.glob("*.json") if p.name != "sealed.json"
                      and p.name not in seal["receipts"])
    if unsealed:
        raise ValueError(f"Receipts added after sealing: {unsealed}")
    bench = json.loads(Path(bench_path).read_text())
    inputs = json.loads(Path(inputs_path).read_text())
    if inputs["benchmark_sha256"] != _digest(bench_path):
        raise ValueError("Benchmark file does not match the digest the search manifest was built from")
    mapping = json.loads(Path(targets_path).read_text())
    by_row = {}
    for t in mapping["targets"]:
        for idx in t["control_rows"]:
            by_row[idx] = (t["mission"], t["archive_id"])
    results = []
    for i, row in enumerate(bench["controls"]):
        mission, aid = by_row[i]
        rp = receipts_dir / f"{mission.lower()}-{aid}.json"
        if rp.name not in seal["receipts"]:
            results.append({"pl_name": row["pl_name"], "host": f"{mission} {aid}", "recovered": False,
                            "recovered_by": None, "error": seal["failures"].get(f"{mission}-{aid}", "missing")})
            continue
        results.append(score_control(row, json.loads(rp.read_text())))
    n = sum(r["recovered"] for r in results)
    return {"benchmark_sha256": _digest(bench_path), "seal_sha256": _digest(receipts_dir / "sealed.json"),
            "thresholds": {"tls_sde_min": TLS_SDE_MIN, "dip_snr_min": DIP_SNR_MIN,
                           "transit_consistency": "src/transit_consistency.py (>=3 transits each >=0.5 of an equal share, >=75% of transits with data)",
                           "period_rel_tol": 0.01, "min_phase_matched_windows": 2},
            "recovered": n, "total": len(results), "recovery_pct": round(100 * n / len(results), 1),
            "controls": results}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search")
    s.add_argument("--manifest", type=Path, default=Path("docs/reports/PIPE-01/blind-search-inputs.json"))
    s.add_argument("--tess-keys", type=Path, default=Path("docs/reports/PIPE-01/blind-tess-products.json"))
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--workers", type=int, default=16)
    s.add_argument("--known-mask", type=Path, help="frozen novelty catalogue: mask catalogued KOIs (PIPE-04)")
    s.add_argument("--keep-map", type=Path, help="JSON {archive_id: [KOI names kept in the curve]}")
    h = sub.add_parser("host", help="search one host (used by `search`)")
    h.add_argument("mission"); h.add_argument("archive_id", type=int)
    h.add_argument("--tess-keys", type=Path, required=True); h.add_argument("--out", type=Path, required=True)
    h.add_argument("--known-mask", type=Path); h.add_argument("--keep-koi", action="append", default=[])
    c = sub.add_parser("score")
    c.add_argument("--receipts", type=Path, required=True)
    c.add_argument("--bench", type=Path, default=Path("controls/benchmark_v1.json"))
    c.add_argument("--inputs", type=Path, default=Path("docs/reports/PIPE-01/blind-search-inputs.json"))
    c.add_argument("--targets", type=Path, default=Path("docs/reports/PIPE-01/control-targets.json"))
    a = ap.parse_args()
    if a.cmd == "host":
        keys = json.loads(a.tess_keys.read_text())
        print(_write_receipt(a.mission, a.archive_id, {str(a.archive_id): keys.get(str(a.archive_id), [])}, a.out,
                             a.known_mask, a.keep_koi))
    elif a.cmd == "search":
        keep_map = json.loads(a.keep_map.read_text()) if a.keep_map else None
        print(json.dumps(run_search(a.manifest, a.tess_keys, a.out, a.workers, a.known_mask, keep_map), indent=1))
    else:
        print(json.dumps(run_score(a.bench, a.receipts, a.inputs, a.targets), indent=1, allow_nan=False))
