"""Inspect per-transit Kepler postage stamps without retaining FITS files.

These flux-weighted centroids are diagnostics. They are not PRF-fitted
difference-image positions or a significance-calibrated centroid veto.
"""
import argparse
import gzip
import hashlib
import json
from importlib.metadata import version
from pathlib import Path

import numpy as np
from astropy.io import fits
from astropy.stats import mad_std
from lightkurve import KeplerTargetPixelFile

from src.archive_stream import open_fits


def window_centroids(t, col, row, epoch, duration):
    """Summarize in-transit and adjacent out-of-transit moments on the same stamp."""
    finite = np.isfinite(t) & np.isfinite(col) & np.isfinite(row)
    distance = abs(t - epoch) / duration
    inside = finite & (distance < 0.5)
    controls = finite & (distance >= 1) & (distance < 2)
    left = controls & (t < epoch)
    right = controls & (t > epoch)
    counts = {"inside": int(inside.sum()), "before": int(left.sum()), "after": int(right.sum())}
    if min(counts.values()) < 3:
        return {"cadences": counts, "status": "insufficient_local_coverage"}
    axes = {}
    for key, x in (("column", col), ("row", row)):
        xi, xo = float(np.median(x[inside])), float(np.median(x[controls]))
        axes[key] = {"inside_pixel": xi, "comparison_pixel": xo, "shift_pixel": xi - xo,
                     "comparison_scatter_pixel": float(mad_std(x[controls]))}
    return {"cadences": counts, "status": "descriptive_only", **axes}


def inspect(path, iteration, *, include_halfway=False):
    raw = path.read_bytes()
    r = json.loads(raw)
    if r["mission"] != "Kepler" or r["time_format"] != "bkjd":
        raise ValueError("Expected Kepler BKJD")
    kic = int(r["archive_id"])
    peak, = [p for p in r["periodic"]["peaks"] if p["iteration"] == iteration]
    epochs = [w["epoch"] for w in peak["windows"] if w["cadences"] > 0]
    duration = float(peak["duration_days"])
    if not np.isfinite(duration) or duration <= 0 or not np.isfinite(epochs).all():
        raise ValueError("Invalid transit windows")
    windows = [("primary", e) for e in epochs]
    if include_halfway:
        period = float(peak["period_days"])
        if not np.isfinite(period) or period <= 0:
            raise ValueError("Invalid peak period")
        midpoint = float(peak["epoch"]) + period/2
        lo, hi = r["coverage"][0][0], r["coverage"][-1][1]
        windows.extend(("halfway", midpoint+n*period) for n in range(
            int(np.ceil((lo-midpoint)/period)), int(np.floor((hi-midpoint)/period)) + 1))
    results = []
    for s in r["segments"]:
        key = s["key"].replace("/lightcurves/", "/target_pixel_files/").replace("_llc.fits", "_lpd-targ.fits.gz")
        with open_fits(key) as buffer, gzip.GzipFile(fileobj=buffer) as gz, fits.open(gz, memmap=False) as hdu:
            tpf = KeplerTargetPixelFile(hdu)
            if int(tpf.targetid) != kic or tpf.time.format != "bkjd":
                raise ValueError(f"Target or time system mismatch: {key}")
            t = np.asarray(tpf.time.value, float)
            relevant = [(kind,e) for kind,e in windows if len(t) and t.min()-duration/2 <= e <= t.max()+duration/2]
            if not relevant:
                continue
            col, row = tpf.estimate_centroids(aperture_mask="pipeline", method="moments")
            for kind, epoch in relevant:
                results.append({"kind": kind, "epoch_bkjd": epoch, "quarter": int(tpf.quarter), "source": key,
                                **window_centroids(t, np.asarray(col), np.asarray(row), epoch, duration)})
    return {"kic": kic, "iteration": iteration, "period_days": peak["period_days"],
            "receipt_sha256": hashlib.sha256(raw).hexdigest(), "expected_covered_epochs": epochs,
            "lightkurve": version("lightkurve"), "requested_windows": [{"kind":k,"epoch_bkjd":e} for k,e in windows], "observations": results,
            "status": "not_a_stage3_centroid_verdict"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("--iteration", type=int, default=0)
    parser.add_argument("--include-halfway", action="store_true")
    args = parser.parse_args()
    print(json.dumps(inspect(args.receipt, args.iteration, include_halfway=args.include_halfway), indent=2, allow_nan=False))
