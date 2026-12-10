"""Fixed-ephemeris photometry diagnostics; never a planet classification."""
import argparse
import hashlib
import json
from importlib.metadata import version
from pathlib import Path

import numpy as np
from astropy.timeseries import BoxLeastSquares
from wotan import flatten

from src.kepler_stream import read_quarter


def fixed_ephemeris_stats(t, flux, error, period, epoch, duration):
    """Use Astropy BLS at the supplied ephemeris, without fitting a new period."""
    t, flux, error = (np.asarray(x, dtype=float) for x in (t, flux, error))
    valid = np.isfinite(t) & np.isfinite(flux) & np.isfinite(error) & (error > 0)
    t, flux, error = t[valid], flux[valid], error[valid]
    if not (len(t) and np.isfinite([period, epoch, duration]).all() and 0 < duration < period/4):
        raise ValueError("Missing measurements or invalid ephemeris")
    phase = ((t - epoch + period/2) % period) - period/2
    primary = abs(phase) < duration/2
    secondary = abs(abs(phase) - period/2) < duration/2
    cycles = np.rint((t - epoch) / period).astype(int)
    n = {"depth": int(primary.sum()), "depth_odd": int((primary & (cycles % 2 == 1)).sum()),
         "depth_even": int((primary & (cycles % 2 == 0)).sum()), "depth_phased": int(secondary.sum())}
    with np.errstate(divide="ignore", invalid="ignore"):
        stats = BoxLeastSquares(t, flux, dy=error).compute_stats(period, duration, epoch)
    depths = {}
    for key, count in n.items():
        depth, uncertainty = stats[key]
        usable = count >= 3 and np.isfinite([depth, uncertainty]).all() and uncertainty > 0
        depths[key] = {"cadences": count, "depth_ppm": float(depth * 1e6) if usable else None,
                       "formal_error_ppm": float(uncertainty * 1e6) if usable else None}
    return depths


def inspect(path, iteration):
    raw = path.read_bytes()
    r = json.loads(raw)
    if r["mission"] != "Kepler" or r["time_format"] != "bkjd":
        raise ValueError("Expected a Kepler receipt on the BKJD time system")
    peak, = [p for p in r["periodic"]["peaks"] if p["iteration"] == iteration]
    period, epoch, duration = (float(peak[k]) for k in ("period_days", "epoch", "duration_days"))
    if not (np.isfinite([period, epoch, duration]).all() and 0 < duration < period/4):
        raise ValueError("Invalid ephemeris")
    kic = int(r["archive_id"])
    series, quarters = [], []
    for segment in r["segments"]:
        key = segment["key"]
        lc = read_quarter(key)
        if int(lc.meta["TARGETID"]) != kic or lc.time.format != "bkjd":
            raise ValueError(f"Target or time system mismatch: {key}")
        t, f, dy = (np.asarray(x.value, float) for x in (lc.time, lc.flux, lc.flux_err))
        good = np.isfinite(t) & np.isfinite(f) & np.isfinite(dy) & (f > 0) & (dy > 0)
        t, f, dy = t[good], f[good], dy[good]
        if len(t) < 30:
            continue
        phase = ((t - epoch + period/2) % period) - period/2
        exclude = (abs(phase) < duration/2) | (abs(abs(phase) - period/2) < duration/2)
        y, trend = flatten(t, f, method="biweight", window_length=3.0, break_tolerance=0.5,
                           mask=exclude, return_trend=True)
        use = np.isfinite(y) & np.isfinite(trend) & (trend > 0)
        if np.any(use):
            series.append(np.column_stack((t[use], y[use], dy[use] / trend[use])))
            quarters.append({"source": key, "quarter": int(lc.meta["QUARTER"]), "cadences": int(use.sum())})
    if not series:
        raise ValueError("No usable quarters")
    t, f, dy = np.concatenate(series).T
    t, keep = np.unique(t, return_index=True)
    f, dy = f[keep], dy[keep]
    # Replay the earlier periodic-pass masks; otherwise a later picked peak can
    # inherit unrelated transit cadences from the peaks TLS already removed.
    retained = np.ones(len(t), dtype=bool)
    prior = [p for p in r["periodic"]["peaks"] if p["iteration"] < iteration]
    for previous in prior:
        retained &= ~BoxLeastSquares(t, f, dy=dy).transit_mask(
            t, previous["period_days"], 2 * previous["duration_days"], previous["epoch"]
        )
    t, f, dy = t[retained], f[retained], dy[retained]
    return {"kic": kic, "iteration": iteration, "period_days": period, "epoch_bkjd": epoch,
            "duration_days": duration, "receipt_sha256": hashlib.sha256(raw).hexdigest(),
            "versions": {k: version(k) for k in ("astropy", "lightkurve", "wotan")},
            "quarters": quarters, "unique_cadences": len(t), "prior_tls_masks": len(prior),
            "fixed_ephemeris_bls": fixed_ephemeris_stats(t, f, dy, period, epoch, duration),
            "caveat": "Formal errors do not account for correlated noise. A phase-0.5 check does not rule out an eccentric binary. This is not a Stage 3 pass."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("--iteration", type=int, default=0)
    args = parser.parse_args()
    print(json.dumps(inspect(args.receipt, args.iteration), indent=2, allow_nan=False))
