"""Measure TLS scores on flux-inverted Kepler light curves.

Default is the first pass only (READY-01). --full runs the release multi-pass search
(same stop rule as control_bench.periodic_search) for the P1-CAL-NULL check."""
import argparse
import json
import time
from pathlib import Path


def invert_flux(flux):
    """Reflect normalized flux about its median, retaining cadence and gaps."""
    import numpy as np
    flux = np.asarray(flux, dtype=float)
    return 2 * np.median(flux) - flux


def measure(archive_id, full=False):
    import numpy as np
    from wotan import flatten
    from src.blind_search import read_manifest_target
    from src.control_bench import TLS_BIN_DAYS, TLS_ITERATIONS, _bin, periodic_search

    started = time.monotonic()
    parts = []
    for key, lc in read_manifest_target("Kepler", archive_id, {}):
        if int(lc.meta["TARGETID"]) != archive_id:
            raise ValueError(f"Target ID mismatch: {key}")
        t, f = np.asarray(lc.time.value, float), np.asarray(lc.flux.value, float)
        good = np.isfinite(t) & np.isfinite(f) & (f > 0)
        order = np.argsort(t[good])
        t, ix = np.unique(t[good][order], return_index=True)
        f = f[good][order][ix]
        if len(t) < 30:
            continue
        t, f = _bin(t, f / np.median(f), TLS_BIN_DAYS)
        f = flatten(t, f, method="biweight", window_length=3.0, break_tolerance=0.5)
        good = np.isfinite(f) & (f > 0)
        parts.append((t[good], f[good]))
    if len(parts) < 8:
        raise ValueError(f"Only {len(parts)} usable products; require at least 8")
    t = np.concatenate([p[0] for p in parts])
    f = np.concatenate([p[1] for p in parts])
    order = np.argsort(t)
    t, ix = np.unique(t[order], return_index=True)
    inv = invert_flux(f[order][ix])
    if not np.all(inv > 0):
        raise ValueError("Reflection produced nonpositive normalized flux")
    result = periodic_search(t, inv, max_passes=TLS_ITERATIONS if full else 1)
    if not result["peaks"] or result["peaks"][0]["sde"] is None:
        raise ValueError("No finite TLS score")
    return {"archive_id": archive_id, "transform": "reflect_flattened_flux_about_median",
            "search": "full" if full else "first_pass",
            "segments": len(parts), "periodic": result, "runtime_s": round(time.monotonic()-started, 1)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive_id", type=int)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--full", action="store_true", help="run every pass of the release search")
    args = parser.parse_args()
    result = measure(args.archive_id, full=args.full)
    tmp = args.out.with_suffix(".tmp")
    tmp.write_text(json.dumps(result, allow_nan=False, indent=2) + "\n")
    tmp.replace(args.out)


if __name__ == "__main__":
    main()
