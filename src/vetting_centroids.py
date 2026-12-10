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


def difference_stamp(t, flux, aperture, epoch, duration):
    """Summarize local out-minus-in Kepler pixel stamps (not a PRF fit)."""
    phase = (t - epoch) / duration
    # Use the same events and bracketing windows as the moment diagnostic.
    masks = (abs(phase) < 0.5, (phase <= -1) & (phase > -2),
             (phase >= 1) & (phase < 2))
    counts = [int(mask.sum()) for mask in masks]
    if min(counts) < 3:
        return {"status": "insufficient_local_coverage", "cadences": counts}
    stacks = []
    for mask in masks:
        pixels = flux[mask]
        n = np.isfinite(pixels).sum(axis=0)
        stacks.append(np.divide(np.nansum(pixels, axis=0), n,
                                out=np.full(n.shape, np.nan), where=n >= 3))
    inside, before, after = stacks
    baseline = 0.5 * (before + after)
    def pixels(a):
        return [[float(x) if np.isfinite(x) else None for x in row] for row in a]
    return {"status": "descriptive_only", "cadences": counts,
            "baseline_electrons_per_s": pixels(baseline),
            "difference_electrons_per_s": pixels(baseline - inside),
            "baseline_drift_electrons_per_s": pixels(after - before),
            "pipeline_aperture": np.asarray(aperture, bool).tolist()}


def inspect(path, iteration, *, include_halfway=False, include_difference=False):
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
                if include_difference:
                    results[-1]["difference_image"] = {
                        "column_zero": int(tpf.column), "row_zero": int(tpf.row),
                        **difference_stamp(t, tpf.flux.value, tpf.pipeline_mask, epoch, duration)}

    return {"kic": kic, "iteration": iteration, "period_days": peak["period_days"],
            "receipt_sha256": hashlib.sha256(raw).hexdigest(), "expected_covered_epochs": epochs,
            "lightkurve": version("lightkurve"), "requested_windows": [{"kind":k,"epoch_bkjd":e} for k,e in windows], "observations": results,
            "status": "not_a_stage3_centroid_verdict"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("--iteration", type=int, default=0)
    parser.add_argument("--include-halfway", action="store_true")
    parser.add_argument("--include-difference", action="store_true")
    args = parser.parse_args()
    print(json.dumps(inspect(args.receipt, args.iteration, include_halfway=args.include_halfway,
                             include_difference=args.include_difference), indent=2, allow_nan=False))
