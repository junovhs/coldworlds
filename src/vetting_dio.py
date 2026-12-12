"""VET-18: vetting stage 4b, difference-image offset (R5, planet-sized background blends).

VET-17 showed that the flux-weighted centroid shift tracks depth, not location. The Kepler Data Validation
approach locates the dimming source directly: the out-of-transit minus in-transit pixel image shows only the
source that dimmed, so fitting the pixel response function (PRF) to it and to the out-of-transit image gives
the source's position relative to the target's (Bryson et al. 2013, PASP 125, 889). Per peak:

  1. For each transit with data, from the streamed target pixel file (quality == 0 cadences only): mean
     in-transit image (|t - epoch| < IN_FRACTION x duration), mean of the two out-of-transit side windows
     (OUT_GAP to WINDOW_DURATIONS durations each side, at least MIN_WINDOW_DAYS), so a linear drift cancels.
     Difference = baseline - in. Per-pixel noise from the MAD of the out-of-transit cadences.
  2. Per target pixel file (one quarter), the transits' images are averaged, and lightkurve's Kepler PRF
     (`lightkurve.prf.KeplerPRF`, the mission's calibrated PRF for that channel) plus a constant background is
     fitted by least squares to the difference image and to the out-of-transit image, on pixels within
     FIT_RADIUS of the brightest out-of-transit aperture pixel. Position errors come from N_MC refits with the
     per-pixel noise added. One offset (difference minus out-of-transit, column and row, pixels) per quarter.
  3. Kepler rolls each quarter, so offsets are combined per season (quarter mod 4) with the same weighted
     mean as VET-17 (errors inflated by sqrt(reduced chi2) when quarters disagree).
  4. dio_sigma is the Gaussian equivalent of the summed chi-square over both axes of every season;
     dio_offset_arcsec is the inverse-variance weighted offset magnitude (Kepler pixel 3.98").

Disclosed limits: the offset is measured from the out-of-transit fit (DV's first reference), and a single
PRF fitted to the out-of-transit image is pulled towards bright neighbours, so a crowded on-target transit can
show a small fixed sky offset; its cost is what the tune side measures on confirmed planets. The catalogue
reference (DV's second) was tried and carried a constant ~2.7" pixel-convention offset, so it is not used. The PRF fit holds scale and rotation fixed (position, flux and background only); a fit
quarter needs a difference-image flux above zero; injections and nulls aren't measured (their signal is not
in the pixels), so the cost is measured on confirmed planets. As a rule-engine metric (`dio`) it is one of
the at most 5 tuned thresholds (DEC-21: a data-chosen cut).
"""
import argparse
import gzip
import hashlib
import json
import warnings
from pathlib import Path

import numpy as np
from scipy import optimize, stats

from src.vetting_centroid_offset import IN_FRACTION, MIN_WINDOW_DAYS, OUT_GAP, WINDOW_DURATIONS, _wmean, peak_epochs

KEPLER_PIXEL_ARCSEC = 3.98
FIT_RADIUS = 3.0     # pixels around the brightest out-of-transit aperture pixel
N_MC = 20
MIN_IN, MIN_OUT_SIDE = 3, 4


def transit_images(t, flux, epoch, duration):
    """(difference, out-of-transit, variance of difference) images for one transit, or None."""
    t = np.asarray(t, float)
    dt = t - epoch
    ok = np.isfinite(t) & np.isfinite(flux).any(axis=(1, 2))
    half = max(WINDOW_DURATIONS * duration, MIN_WINDOW_DAYS)
    inside = ok & (np.abs(dt) < IN_FRACTION * duration)
    before = ok & (dt <= -OUT_GAP * duration) & (dt >= -half)
    after = ok & (dt >= OUT_GAP * duration) & (dt <= half)
    if inside.sum() < MIN_IN or before.sum() < MIN_OUT_SIDE or after.sum() < MIN_OUT_SIDE:
        return None
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        im_in = np.nanmean(flux[inside], axis=0)
        base = 0.5 * (np.nanmean(flux[before], axis=0) + np.nanmean(flux[after], axis=0))
        out = flux[before | after]
        # per-cadence scatter after removing each side's mean
        resid = np.concatenate([flux[before] - np.nanmean(flux[before], axis=0),
                                flux[after] - np.nanmean(flux[after], axis=0)])
        sig = 1.4826 * np.nanmedian(np.abs(resid - np.nanmedian(resid, axis=0)), axis=0)
    n_out = (before | after).sum()
    var = sig ** 2 * (1.0 / inside.sum() + 1.0 / n_out)
    del out
    return base - im_in, base, var


def fit_prf(image, var, prf, mask, start):
    """Least-squares Kepler PRF + constant fit; returns (col, row, flux) or None."""
    w = 1.0 / np.sqrt(np.where(var > 0, var, np.nan))
    good = mask & np.isfinite(image) & np.isfinite(w)
    if good.sum() < 6:
        return None
    c0, r0 = start
    f0 = max(float(np.nansum(image[good])), 1.0)

    def resid(p):
        model = prf(p[0], p[1], p[2]) + p[3]
        return ((image - model) * w)[good]
    lo = [c0 - FIT_RADIUS, r0 - FIT_RADIUS, 0.0, -np.inf]
    hi = [c0 + FIT_RADIUS, r0 + FIT_RADIUS, np.inf, np.inf]
    try:
        sol = optimize.least_squares(resid, [c0, r0, f0, 0.0], bounds=(lo, hi), x_scale=[0.1, 0.1, f0, f0 * 0.01 + 1])
    except Exception:
        return None
    if not sol.success:
        return None
    return float(sol.x[0]), float(sol.x[1]), float(sol.x[2])


def quarter_offset(diff, oot, var, prf, mask, start, rng, n_mc=N_MC):
    """Offset of the difference-image source from the out-of-transit fit, with Monte Carlo errors."""
    d = fit_prf(diff, var, prf, mask, start)
    o = fit_prf(oot, var, prf, mask, start)   # out-of-transit noise is far smaller; same weights keep it simple
    if d is None or o is None or d[2] <= 0:
        return None
    sd = np.sqrt(np.where(np.isfinite(var) & (var > 0), var, 0.0))
    sims = []
    for _ in range(n_mc):
        s = fit_prf(diff + rng.normal(0, 1, diff.shape) * sd, var, prf, mask, (d[0], d[1]))
        if s is not None:
            sims.append(s[:2])
    if len(sims) < max(5, n_mc // 2):
        return None
    sims = np.asarray(sims)
    ec, er = (float(max(np.std(sims[:, i], ddof=1), 1e-4)) for i in (0, 1))
    return {"dcol": d[0] - o[0], "drow": d[1] - o[1], "ecol": ec, "erow": er,
            "diff_col": d[0], "diff_row": d[1], "oot_col": o[0], "oot_row": o[1],
            "diff_flux": d[2], "oot_flux": o[2], "n_mc": len(sims)}


def sky_offset(wcs, q, col0, row0):
    """Difference-minus-out-of-transit offset on the sky (east, north; arcsec) and its errors, via the
    target pixel file's WCS. Both positions go through the same transform, so a constant pixel-convention
    shift cancels; the Jacobian carries the pixel errors to the sky."""
    def world(c, r):
        sc = wcs.pixel_to_world(c - col0, r - row0)
        return float(sc.ra.deg), float(sc.dec.deg)
    ra_o, de_o = world(q["oot_col"], q["oot_row"])
    cosd = np.cos(np.radians(de_o))

    def en(c, r):
        ra, de = world(c, r)
        return np.array([((ra - ra_o + 180) % 360 - 180) * cosd * 3600, (de - de_o) * 3600])
    d = en(q["diff_col"], q["diff_row"])
    jc = en(q["diff_col"] + 0.01, q["diff_row"]) - d
    jr = en(q["diff_col"], q["diff_row"] + 0.01) - d
    J = np.column_stack([jc, jr]) / 0.01
    cov = J @ np.diag([q["ecol"] ** 2, q["erow"] ** 2]) @ J.T
    return {"de_arcsec": float(d[0]), "dn_arcsec": float(d[1]),
            "ee_arcsec": float(np.sqrt(cov[0, 0])), "en_arcsec": float(np.sqrt(cov[1, 1]))}


MIN_QUARTERS = 3   # an empirical scatter needs at least three independent quarters


def _robust_axis(values, errors):
    """Median offset and its error: the larger of the scatter-based standard error of the median
    (1.2533 x 1.4826 x MAD / sqrt(n)) and the formal error of the weighted mean. Parameter-free and robust
    to a single quarter with a bad fit and a tiny formal error."""
    v, e = np.asarray(values, float), np.asarray(errors, float)
    med = float(np.median(v))
    emp = 1.2533 * 1.4826 * float(np.median(np.abs(v - med))) / np.sqrt(len(v))
    formal = float(np.sqrt(1 / np.sum(1 / e ** 2)))
    return med, max(emp, formal)


def combine_sky(quarters):
    """Main metric: every quarter's sky offset combined. A real background source holds one sky position while
    Kepler rolls; pixel-frame systematics rotate with the season, so they show up as scatter between quarters,
    and the error comes from that scatter (robust median, not a weighted mean a single tiny-error quarter can
    dominate). Fewer than MIN_QUARTERS quarters: the offset is reported but dio_sigma stays None (no veto)."""
    out = {"dio_quarters": len(quarters), "dio_seasons": len({int(q["quarter"]) % 4 for q in quarters}),
           "dio_chi2": None, "dio_p": None, "dio_sigma": None, "dio_offset_arcsec": None,
           "dio_east_arcsec": None, "dio_north_arcsec": None}
    if not quarters:
        return out
    me, ee = _robust_axis([q["de_arcsec"] for q in quarters], [q["ee_arcsec"] for q in quarters])
    mn, en = _robust_axis([q["dn_arcsec"] for q in quarters], [q["en_arcsec"] for q in quarters])
    out.update(dio_offset_arcsec=float(np.hypot(me, mn)), dio_east_arcsec=me, dio_north_arcsec=mn,
               dio_east_err=ee, dio_north_err=en)
    if len(quarters) < MIN_QUARTERS:
        return out
    chi2 = (me / ee) ** 2 + (mn / en) ** 2
    p = float(stats.chi2.sf(chi2, 2))
    out.update(dio_chi2=float(chi2), dio_p=p, dio_sigma=float(min(stats.norm.isf(max(p, 1e-300)), 37.0)))
    return out


def combine(quarters):
    """quarters: dicts from quarter_offset plus 'quarter'. Returns the per-peak difference-image metric."""
    seasons = {}
    for q in quarters:
        seasons.setdefault(int(q["quarter"]) % 4, []).append(q)
    out = {"dio_quarters": len(quarters), "dio_seasons": len(seasons), "dio_chi2": None, "dio_p": None,
           "dio_sigma": None, "dio_offset_arcsec": None, "seasons": []}
    if not seasons:
        return out
    chi2, offs, wts = 0.0, [], []
    for s, qs in sorted(seasons.items()):
        mc, ec = _wmean([q["dcol"] for q in qs], [q["ecol"] for q in qs])
        mr, er = _wmean([q["drow"] for q in qs], [q["erow"] for q in qs])
        c = (mc / ec) ** 2 + (mr / er) ** 2
        chi2 += c
        off = float(np.hypot(mc, mr)) * KEPLER_PIXEL_ARCSEC
        offs.append(off)
        wts.append(1.0 / (ec ** 2 + er ** 2))
        out["seasons"].append({"season": s, "n": len(qs), "dcol": mc, "ecol": ec, "drow": mr, "erow": er,
                               "chi2": c, "offset_arcsec": off})
    p = float(stats.chi2.sf(chi2, 2 * len(seasons)))
    out.update(dio_chi2=float(chi2), dio_p=p, dio_sigma=float(min(stats.norm.isf(max(p, 1e-300)), 37.0)),
               dio_offset_arcsec=float(np.average(offs, weights=wts)))
    return out


def measure(receipt, peak, seed=0, epochs=None, sign=1):
    """epochs: event centres in the target pixel files' own time (default: the peak's windows with data).
    sign=-1 measures a brightening (reflected nulls, VET-25): the difference image is in-transit minus baseline."""
    from astropy.io import fits
    from lightkurve import KeplerTargetPixelFile
    from lightkurve.prf import KeplerPRF
    from src.archive_stream import open_fits

    kic = int(receipt["archive_id"])
    duration = float(peak["duration_days"])
    epochs = peak_epochs(peak) if epochs is None else [float(e) for e in epochs]
    rng = np.random.default_rng(seed)
    quarters, files = [], []
    for seg in receipt["segments"]:
        key = seg["key"].replace("/lightcurves/", "/target_pixel_files/").replace("_llc.fits", "_lpd-targ.fits.gz")
        with open_fits(key) as buf, gzip.GzipFile(fileobj=buf) as gz, fits.open(gz, memmap=False) as hdu:
            tpf = KeplerTargetPixelFile(hdu)
            if int(tpf.targetid) != kic:
                raise ValueError(f"target mismatch in {key}")
            t = np.asarray(tpf.time.value, float)
            fin = t[np.isfinite(t)]
            todo = [e for e in epochs if len(fin) and fin.min() - duration <= e <= fin.max() + duration]
            if not todo:
                continue
            flux = np.asarray(tpf.flux.value, float)
            flux[np.asarray(tpf.quality) != 0] = np.nan
            imgs = [x for x in (transit_images(t, flux, e, duration) for e in todo) if x is not None]
            files.append(key)
            if not imgs:
                continue
            diff = sign * np.mean([x[0] for x in imgs], axis=0)
            oot = np.mean([x[1] for x in imgs], axis=0)
            var = np.sum([x[2] for x in imgs], axis=0) / len(imgs) ** 2
            ny, nx = diff.shape
            prf_model = KeplerPRF(channel=int(tpf.channel), shape=(ny, nx), column=int(tpf.column), row=int(tpf.row))
            ap = np.asarray(tpf.pipeline_mask, bool)
            brightest = np.unravel_index(np.nanargmax(np.where(ap, oot, -np.inf)), oot.shape)
            yy, xx = np.mgrid[0:ny, 0:nx]
            mask = np.hypot(yy - brightest[0], xx - brightest[1]) <= FIT_RADIUS
            start = (int(tpf.column) + brightest[1] + 0.5, int(tpf.row) + brightest[0] + 0.5)
            q = quarter_offset(diff, oot, var, lambda c, r, f: prf_model(c, r, f, 1.0, 1.0, 0.0), mask, start, rng)
            if q:
                q.update(sky_offset(tpf.wcs, q, int(tpf.column), int(tpf.row)))
                quarters.append({**q, "quarter": int(tpf.quarter), "transits": len(imgs)})
    res = combine_sky(quarters)
    res["pixel_frame"] = combine(quarters)   # diagnostic: per-season pixel-frame view (not the metric)
    res["quarters"] = quarters
    res["tpf_files"] = len(files)
    return res


def _one(args):
    run, r = args
    rec_path = Path(run, r["kind"], f"{r['kic']}.json")
    raw = rec_path.read_bytes()
    rec = json.loads(raw)
    peak, = [p for p in rec["periodic"]["peaks"] if p["iteration"] == r["pass_number"] - 1]
    row = {k: r.get(k) for k in ("label", "kind", "kic", "pass_number", "period_days", "sde", "ref", "side")}
    row["receipt_sha256"] = hashlib.sha256(raw).hexdigest()
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            row.update(measure(rec, peak, seed=int(r["kic"]) * 10 + int(r["pass_number"])))
    except Exception as e:   # recorded, never silently dropped
        row["error"] = f"{type(e).__name__}: {e}"
    return row


def summarize(rows):
    out = {}
    for lab in sorted({r["label"] for r in rows}):
        rs = [r for r in rows if r["label"] == lab]
        sig = sorted(r["dio_sigma"] for r in rs if r.get("dio_sigma") is not None)
        out[lab] = {"peaks": len(rs), "measured": len(sig), "errors": sum("error" in r for r in rs),
                    "sigma_median": float(np.median(sig)) if sig else None,
                    "sigma_max": sig[-1] if sig else None,
                    "at_least": {str(t): sum(s >= t for s in sig) for t in (3, 4, 5, 10)}}
    return out


def run_tune(run, koi_csv, out, labels, which, workers=4, only=None):
    from concurrent.futures import ProcessPoolExecutor
    from src.vetting_tune import collect
    rows = [r for r in collect(run, koi_csv) if r["label"] in labels and r["side"] == which]
    if only:
        rows = [r for r in rows if r.get("ref") in only]
    done = {}
    if Path(out).exists():
        done = {(d["kind"], d["kic"], d["pass_number"]): d for d in json.loads(Path(out).read_text())["rows"]
                if "error" not in d}
    res = list(done.values())
    todo = [r for r in rows if (r["kind"], r["kic"], r["pass_number"]) not in done]

    def write():
        Path(out).write_text(json.dumps({"labels": sorted(labels), "side": which, "summary": summarize(res),
                                         "settings": {"window_durations": WINDOW_DURATIONS,
                                                      "min_window_days": MIN_WINDOW_DAYS, "in_fraction": IN_FRACTION,
                                                      "out_gap": OUT_GAP, "fit_radius": FIT_RADIUS, "n_mc": N_MC,
                                                      "prf": "lightkurve.prf.KeplerPRF",
                                                      "min_quarters": MIN_QUARTERS, "combine": "sky-frame median, robust error"},
                                         "rows": sorted(res, key=lambda d: (d["label"], d["kic"], d["pass_number"]))},
                                        indent=1) + "\n")
    with ProcessPoolExecutor(workers) as ex:
        for row in ex.map(_one, [(run, r) for r in todo]):
            res.append(row)
            write()
            print(row["label"], row["kic"], row.get("ref"), row.get("dio_sigma"), row.get("dio_offset_arcsec"),
                  row.get("error"), flush=True)
    write()
    return summarize(res)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["tune"])
    ap.add_argument("run")
    ap.add_argument("koi_csv")
    ap.add_argument("out")
    ap.add_argument("--labels", default="fp,known")
    ap.add_argument("--side", default="tune")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--only", default="", help="comma-separated KOI refs (a quick look; not the receipt)")
    a = ap.parse_args()
    only = set(a.only.split(",")) - {""}
    print(json.dumps(run_tune(a.run, a.koi_csv, a.out, set(a.labels.split(",")), a.side, a.workers, only), indent=1))
