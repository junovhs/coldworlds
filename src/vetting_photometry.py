"""Fixed-ephemeris photometry diagnostics; never a planet classification."""
import argparse
import hashlib
import json
from importlib.metadata import version
from pathlib import Path

import numpy as np
from astropy.timeseries import BoxLeastSquares
from lightkurve import KeplerLightCurve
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


def folded_profile(t, flux, error, period, epoch, duration):
    """Package near-transit native cadences in days relative to the known midpoint."""
    valid = np.isfinite(t) & np.isfinite(flux) & np.isfinite(error) & (error > 0)
    lc = KeplerLightCurve(time=t[valid], time_format="bkjd", flux=flux[valid], flux_err=error[valid])
    fold = lc.fold(period=period, epoch_time=epoch)
    phase = np.asarray(fold.time.to_value("d"), dtype=float)
    use = abs(phase) < 2 * duration
    baseline = use & (abs(phase) >= duration)
    inside = abs(phase) < 0.5 * duration
    if np.count_nonzero(inside) < 3 or np.count_nonzero(baseline) < 3:
        raise ValueError("Not enough cadences for a folded profile")
    norm = np.median(fold.flux.value[baseline])
    if not np.isfinite(norm) or norm <= 0:
        raise ValueError("Invalid folded profile normalization")
    return {"delta_days": phase[use].tolist(),
            "relative_flux": (fold.flux.value[use] / norm).tolist(),
            "formal_flux_error": (fold.flux_err.value[use] / norm).tolist(),
            "in_transit_cadences": int(inside.sum()), "baseline_cadences": int(baseline.sum()),
            "normalization": float(norm)}


def event_depths(t, flux, error, period, epoch, duration):
    """Measure each predicted primary and halfway dip against its own local baseline."""
    if not (len(t) and np.isfinite([period, epoch, duration]).all() and 0 < duration < period/8):
        raise ValueError("Invalid series or ephemeris for separate dip checks")
    t, flux, error = (np.asarray(a, dtype=float) for a in (t, flux, error))
    valid = np.isfinite(t) & np.isfinite(flux) & np.isfinite(error) & (error > 0)
    t, flux, error = t[valid], flux[valid], error[valid]
    if not len(t):
        raise ValueError("No usable measurements")
    results = []
    for name, offset in (("primary", 0), ("halfway", 0.5)):
        e0 = epoch + offset * period
        for n in range(int(np.ceil((t.min()-e0)/period)), int(np.floor((t.max()-e0)/period)) + 1):
            e = e0 + n * period
            rel = (t - e) / duration
            inside = abs(rel) < 0.5
            before = (rel <= -1) & (rel >= -2)
            after = (rel >= 1) & (rel <= 2)
            use = inside | before | after
            counts = dict(inside=int(inside.sum()), before=int(before.sum()), after=int(after.sum()))
            row = dict(kind=name, cycle=n, epoch_bkjd=float(e), cadences=counts,
                       depth_ppm=None, formal_error_ppm=None)
            if min(counts.values()) >= 3:
                norm = np.median(flux[before | after])
                if norm > 0 and np.isfinite(norm):
                    with np.errstate(divide="ignore", invalid="ignore"):
                        depth, err = BoxLeastSquares(t[use], flux[use]/norm, dy=error[use]/norm
                                                     ).compute_stats(period, duration, e)["depth"]
                    if np.isfinite([depth, err]).all() and err > 0:
                        row.update(depth_ppm=float(depth*1e6), formal_error_ppm=float(err*1e6))
            results.append(row)
    return results


def inspect(path, iteration, *, include_fold=False, include_events=False):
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
    result = {"kic": kic, "iteration": iteration, "period_days": period, "epoch_bkjd": epoch,
            "duration_days": duration, "receipt_sha256": hashlib.sha256(raw).hexdigest(),
            "versions": {k: version(k) for k in ("astropy", "lightkurve", "wotan")},
            "quarters": quarters, "unique_cadences": len(t), "prior_tls_masks": len(prior),
            "fixed_ephemeris_bls": fixed_ephemeris_stats(t, f, dy, period, epoch, duration),
            "caveat": "Formal errors do not account for correlated noise. A phase-0.5 check does not rule out an eccentric binary. This is not a Stage 3 pass."}

    if include_events:
        result["individual_windows"] = event_depths(t, f, dy, period, epoch, duration)
    if include_fold:
        result["folded_profile"] = folded_profile(t, f, dy, period, epoch, duration)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("--iteration", type=int, default=0)
    parser.add_argument("--include-fold", action="store_true")
    parser.add_argument("--include-events", action="store_true")
    args = parser.parse_args()
    print(json.dumps(inspect(args.receipt, args.iteration, include_fold=args.include_fold, include_events=args.include_events), indent=2, allow_nan=False))
