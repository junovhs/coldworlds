"""VET-17: vetting stage 4, the in-transit shift of the flux-weighted centroid (R5, planet-sized false positives).

A background eclipsing binary inside the aperture pulls the light-weighted centroid towards itself when it
dims, so its centroid moves during the dip; a transit on the target barely moves it. Per peak:

  1. For each transit with data, take the Kepler target pixel file (streamed, never stored) and lightkurve's
     flux-weighted (moments) centroid on the pipeline aperture, quality == 0 cadences only.
  2. Fit a straight line to the out-of-transit centroid (1 to WINDOW_DURATIONS durations from mid-transit,
     at least MIN_WINDOW_DAYS) and take the mean in-transit residual (central 80% of the transit) with its
     error from the out-of-transit scatter. One shift per axis per transit.
  3. Kepler rolls 90 degrees each quarter, so a fixed sky offset maps to different pixel directions by season.
     Transits are combined per season (quarter mod 4): weighted mean shift per axis, its error inflated by
     sqrt(reduced chi2) when the transits disagree more than their errors allow (red noise).
  4. centroid_chi2 sums (shift / error)^2 over both axes of every season; centroid_sigma is the Gaussian
     equivalent of its chi2 tail probability with 2 x seasons degrees of freedom.

Also reported: the implied source offset, shift x (1 - delta) / delta in arcsec (delta = fractional depth,
Kepler pixel 3.98"), the standard first-order estimate of how far from the centroid the dimming source sits.

What it cannot see, disclosed: injections are added to the light curve only, so their pixels carry no signal
(injected and null kinds are not measured: their cost has to be measured on confirmed planets), and a
blend that is unresolved inside one pixel barely moves the centroid. As a rule-engine metric (`cent`) it is
one of the at most 5 tuned thresholds (DEC-21: a data-chosen cut).
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy import stats

KEPLER_PIXEL_ARCSEC = 3.98
WINDOW_DURATIONS = 3.0
MIN_WINDOW_DAYS = 0.75
IN_FRACTION = 0.4          # in-transit = |t - epoch| < IN_FRACTION x duration (central 80%)
OUT_GAP = 1.0              # out-of-transit starts at OUT_GAP x duration from mid-transit
MIN_IN, MIN_OUT_SIDE = 3, 4


def event_shift(t, col, row, epoch, duration):
    """In-minus-out centroid residual (pixels) for one transit, or None without enough local data."""
    t, col, row = (np.asarray(a, float) for a in (t, col, row))
    ok = np.isfinite(t) & np.isfinite(col) & np.isfinite(row)
    dt = t - epoch
    half = max(WINDOW_DURATIONS * duration, MIN_WINDOW_DAYS)
    inside = ok & (np.abs(dt) < IN_FRACTION * duration)
    out = ok & (np.abs(dt) >= OUT_GAP * duration) & (np.abs(dt) <= half)
    if inside.sum() < MIN_IN or (out & (dt < 0)).sum() < MIN_OUT_SIDE or (out & (dt > 0)).sum() < MIN_OUT_SIDE:
        return None
    res = {"epoch": float(epoch), "n_in": int(inside.sum()), "n_out": int(out.sum())}
    for name, x in (("col", col), ("row", row)):
        coef = np.polyfit(dt[out], x[out], 1)
        r_out = x[out] - np.polyval(coef, dt[out])
        r_in = x[inside] - np.polyval(coef, dt[inside])
        scatter = 1.4826 * np.median(np.abs(r_out - np.median(r_out)))
        if not np.isfinite(scatter) or scatter <= 0:
            scatter = float(np.std(r_out)) or 1e-6
        res[f"d{name}"] = float(np.mean(r_in))
        res[f"e{name}"] = float(scatter * np.sqrt(1 / inside.sum() + 1 / out.sum()))
    return res


def _wmean(values, errors):
    v, e = np.asarray(values, float), np.asarray(errors, float)
    w = 1 / e ** 2
    m = float(np.sum(w * v) / np.sum(w))
    err = float(np.sqrt(1 / np.sum(w)))
    if len(v) > 1:
        red = float(np.sum(w * (v - m) ** 2) / (len(v) - 1))
        err *= np.sqrt(max(1.0, red))
    return m, err


def combine(events, depth_frac=None):
    """events: dicts from event_shift plus 'quarter'. Returns the per-peak centroid metric."""
    seasons = {}
    for ev in events:
        seasons.setdefault(int(ev["quarter"]) % 4, []).append(ev)
    out = {"centroid_events": len(events), "centroid_seasons": len(seasons), "centroid_chi2": None,
           "centroid_sigma": None, "source_offset_arcsec": None, "seasons": []}
    if not seasons:
        return out
    chi2, offsets = 0.0, []
    for s, evs in sorted(seasons.items()):
        mc, ec = _wmean([e["dcol"] for e in evs], [e["ecol"] for e in evs])
        mr, er = _wmean([e["drow"] for e in evs], [e["erow"] for e in evs])
        c = (mc / ec) ** 2 + (mr / er) ** 2
        chi2 += c
        shift = float(np.hypot(mc, mr))
        off = None
        if depth_frac and 0 < depth_frac < 1:
            off = shift * (1 - depth_frac) / depth_frac * KEPLER_PIXEL_ARCSEC
            offsets.append((c, off))
        out["seasons"].append({"season": s, "n": len(evs), "dcol": mc, "ecol": ec, "drow": mr, "erow": er,
                               "chi2": c, "source_offset_arcsec": off})
    dof = 2 * len(seasons)
    p = float(stats.chi2.sf(chi2, dof))
    out["centroid_chi2"] = float(chi2)
    out["centroid_p"] = p
    out["centroid_sigma"] = float(min(stats.norm.isf(max(p, 1e-300)), 37.0))
    if offsets:   # the offset from the season that carries the most evidence
        out["source_offset_arcsec"] = float(max(offsets)[1])
    return out


def peak_epochs(peak):
    return [float(w["epoch"]) for w in peak["windows"] if w.get("cadences", 0) > 0]


def measure(receipt, peak, fetch=None):
    """Stream each needed target pixel file once and measure every transit in it."""
    from src.archive_stream import open_fits
    from astropy.io import fits
    from lightkurve import KeplerTargetPixelFile

    kic = int(receipt["archive_id"])
    duration = float(peak["duration_days"])
    epochs = peak_epochs(peak)
    events, files = [], []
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
            good = np.asarray(tpf.quality) == 0
            col, row = tpf.estimate_centroids(aperture_mask="pipeline", method="moments")
            col, row = np.where(good, np.asarray(col, float), np.nan), np.where(good, np.asarray(row, float), np.nan)
            files.append(key)
            for e in todo:
                ev = event_shift(t, col, row, e, duration)
                if ev:
                    events.append({**ev, "quarter": int(tpf.quarter)})
    depth = 1.0 - float(peak["depth"]) if peak.get("depth") is not None else None
    res = combine(events, depth)
    res["events"] = events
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
        row.update(measure(rec, peak))
    except Exception as e:   # recorded, never silently dropped
        row["error"] = f"{type(e).__name__}: {e}"
    return row


def summarize(rows):
    out = {}
    for lab in sorted({r["label"] for r in rows}):
        rs = [r for r in rows if r["label"] == lab]
        sig = sorted(r["centroid_sigma"] for r in rs if r.get("centroid_sigma") is not None)
        out[lab] = {"peaks": len(rs), "measured": len(sig), "errors": sum("error" in r for r in rs),
                    "sigma_median": float(np.median(sig)) if sig else None,
                    "sigma_max": sig[-1] if sig else None,
                    "at_least": {str(t): sum(s >= t for s in sig) for t in (3, 5, 10, 20)}}
    return out


def run_tune(run, koi_csv, out, labels, which, workers=4):
    from concurrent.futures import ProcessPoolExecutor
    from src.vetting_tune import collect
    rows = [r for r in collect(run, koi_csv) if r["label"] in labels and r["side"] == which]
    done = {}
    if Path(out).exists():
        done = {(d["kind"], d["kic"], d["pass_number"]): d for d in json.loads(Path(out).read_text())["rows"]
                if "error" not in d}
    res = [done[k] for k in done]
    todo = [r for r in rows if (r["kind"], r["kic"], r["pass_number"]) not in done]

    def write():
        Path(out).write_text(json.dumps({"labels": sorted(labels), "side": which, "summary": summarize(res),
                                         "settings": {"window_durations": WINDOW_DURATIONS,
                                                      "min_window_days": MIN_WINDOW_DAYS,
                                                      "in_fraction": IN_FRACTION, "out_gap": OUT_GAP},
                                         "rows": sorted(res, key=lambda d: (d["label"], d["kic"], d["pass_number"]))},
                                        indent=1) + "\n")
    with ProcessPoolExecutor(workers) as ex:
        for row in ex.map(_one, [(run, r) for r in todo]):
            res.append(row)
            write()
            print(row["label"], row["kic"], row.get("ref"), row.get("centroid_sigma"),
                  row.get("source_offset_arcsec"), row.get("error"), flush=True)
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
    a = ap.parse_args()
    print(json.dumps(run_tune(a.run, a.koi_csv, a.out, set(a.labels.split(",")), a.side, a.workers), indent=1))
