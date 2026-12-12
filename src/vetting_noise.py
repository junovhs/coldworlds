"""VET-19: light-curve-only noise checks for the false alarms that survive frozen rule 1 (DEC-20, DEC-23).

Every metric reads one DEC-14-passing peak plus the curve the search saw (nulls: src.null_w1.transformed_curve;
real and injected stars: src.vetting_eb.curve_for), with earlier passes masked as src.vetting_eb.mask_prior does.

Per-event depths use a red-noise-aware error: sigma_dur is the robust scatter of box means of the transit's width
taken at many out-of-transit positions of the same curve, scaled by sqrt(n_typ / n_i) for an event with n_i points.

  single_share    max single-event SNR / combined SNR (DR25 used max SES / MES > 0.8 for long periods). One
                  dominant dip plus filler events gives a value near 1; a real periodic transit gives ~1/sqrt(N).
  drop_snr        combined SNR after removing the strongest event. Real signals keep most of theirs.
  drop_frac       drop_snr / combined SNR.
  depth_chi2r     reduced chi2 of event depths about their weighted mean (consistent depths ~1).
  share_norm      single_share x sqrt(n_events): 1 for N equal events whatever N, so 3-transit signals are not
                  penalised for having few events (derived from stored fields).
  drop_norm       drop_frac / sqrt((N - 1) / N): 1 for N equal events (derived).
  recur           1 if another pass of the same receipt returns this period within 1% (the search masked the
                  signal and it came back: variability or systematics, not a transit). Read from the receipt.

Spacecraft-event timing (VET-19 item 1) is already measured as rule 1's `edge` metric (distance of events to data
edges and gaps) and the Kepler-year arc; it is not duplicated. Rotation aliases (item 4) need the unflattened
curve, which the null rebuild does not keep; deferred (see vet19.md).

Thresholds are set by the adoption rule (Science, DEC-23): at a fixed planted-planet loss (<= 1% of tune-half
recovered injections surviving rule 1), never at the null survivors; a check is kept only if it then removes at
least half of the 30-300 d tune-half null survivors.

  python -m src.vetting_noise measure RUN KOI_CSV RULE_JSON OUT_JSON [--workers 4]
  python -m src.vetting_noise adopt OUT_JSON REPORT_JSON
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np

MIN_EVENT_POINTS = 3
SCAN_WINDOWS = 2000

# metric -> direction that flags noise ("hi": flag when value >= threshold; "lo": flag when value <= threshold)
METRICS = {"single_share": "hi", "drop_frac": "lo", "share_norm": "hi", "drop_norm": "lo",
           "depth_chi2r": "hi", "recur": "hi"}
MAX_PLANTED_LOSS = 0.01
MIN_NULL_REMOVED = 0.5
BAND = (30.0, 300.0)


def _mad(x):
    x = np.asarray(x, float)
    return float(1.4826 * np.median(np.abs(x - np.median(x))))


def box_scatter(t, f, duration, in_mask, rng=None):
    """Robust scatter of mean flux in boxes of width `duration` placed over out-of-transit data; also the
    median number of points per box. Red noise at the transit's timescale shows up here, not in sigma/sqrt(n)."""
    rng = rng or np.random.default_rng(0)
    t, f = np.asarray(t, float), np.asarray(f, float)
    to, fo = t[~in_mask], f[~in_mask]
    if len(to) < 50:
        return None, None
    csum = np.r_[0.0, np.cumsum(fo)]
    centres = rng.uniform(to[0], to[-1], SCAN_WINDOWS)
    lo = np.searchsorted(to, centres - duration / 2)
    hi = np.searchsorted(to, centres + duration / 2)
    n = hi - lo
    ok = n >= MIN_EVENT_POINTS
    if ok.sum() < 30:
        return None, None
    means = (csum[hi[ok]] - csum[lo[ok]]) / n[ok]
    return _mad(means), float(np.median(n[ok]))


def event_depths(t, f, period, epoch, duration):
    """Per-event (centre, depth, n) for every transit window holding >= MIN_EVENT_POINTS points."""
    t, f = np.asarray(t, float), np.asarray(f, float)
    k = np.round((t - epoch) / period)
    dt = t - (epoch + k * period)
    inn = np.abs(dt) <= duration / 2
    out = []
    for kk in np.unique(k[inn]):
        sel = inn & (k == kk)
        if sel.sum() >= MIN_EVENT_POINTS:
            out.append((float(epoch + kk * period), float(1.0 - np.mean(f[sel])), int(sel.sum())))
    return out, inn


def combined(depths, errs):
    w = 1.0 / np.asarray(errs) ** 2
    d = np.asarray(depths)
    mean = float(np.sum(w * d) / np.sum(w))
    return mean, float(mean * math.sqrt(np.sum(w)))


def measure(t, f, period, epoch, duration):
    ev, inn = event_depths(t, f, period, epoch, duration)
    base = {"n_events": len(ev)}
    if len(ev) < 2:
        return {**base, "single_share": None, "drop_snr": None, "drop_frac": None, "depth_chi2r": None}
    sig, n_typ = box_scatter(t, f, duration, inn)
    if not sig:
        return {**base, "single_share": None, "drop_snr": None, "drop_frac": None, "depth_chi2r": None}
    d = np.array([e[1] for e in ev])
    err = np.array([sig * math.sqrt(n_typ / e[2]) for e in ev])
    snr_i = d / err
    mean, snr = combined(d, err)
    i = int(np.argmax(snr_i))
    keep = np.arange(len(d)) != i
    _, drop = combined(d[keep], err[keep])
    chi2r = float(np.sum(((d - mean) / err) ** 2) / (len(d) - 1))
    return {**base, "sigma_dur": sig, "snr": snr, "max_event_snr": float(snr_i[i]),
            "single_share": float(snr_i[i] / snr) if snr > 0 else None,
            "drop_snr": drop, "drop_frac": float(drop / snr) if snr > 0 else None, "depth_chi2r": chi2r}


def recurs(receipt, peak, tol=0.01):
    p0 = peak["period_days"]
    return int(any(p["iteration"] != peak["iteration"] and abs(p["period_days"] / p0 - 1) <= tol
                   for p in receipt["periodic"]["peaks"]))


def for_peak(receipt, peak, curve):
    from src.vetting_eb import mask_prior
    t, f = mask_prior(curve[0], curve[1], receipt, peak["iteration"])
    return {**measure(t, f, peak["period_days"], peak["epoch"], peak["duration_days"]),
            "recur": recurs(receipt, peak)}


def derive(row):
    """Event-count-normalised metrics from stored fields (so earlier measurements need no rebuild)."""
    n, sh, dr = row.get("n_events"), row.get("single_share"), row.get("drop_frac")
    out = dict(row)
    out["share_norm"] = sh * math.sqrt(n) if (sh is not None and n) else None
    out["drop_norm"] = dr / math.sqrt((n - 1) / n) if (dr is not None and n and n > 1) else None
    return out


def flags(row, thresholds):
    row = derive(row)
    out = []
    for m, th in thresholds.items():
        v = row.get(m)
        if th is None or v is None:
            continue
        if (METRICS[m] == "hi" and v >= th) or (METRICS[m] == "lo" and v <= th):
            out.append(m)
    return out


def threshold_at_loss(values, direction, max_loss=MAX_PLANTED_LOSS):
    """Loosest-to-planted threshold flagging at most floor(max_loss * n) planted rows (ties counted in full).
    Returns None when even the most extreme planted value cannot be cleared (no allowance and ties)."""
    v = sorted(x for x in values if x is not None)
    if not v:
        return None
    allow = int(math.floor(max_loss * len(v)))
    if direction == "hi":
        cand = v[len(v) - 1 - allow]          # flag strictly above the (allow+1)-th largest planted value
        th = math.nextafter(cand, math.inf)
        return th if sum(x >= th for x in v) <= allow else None
    cand = v[allow]
    th = math.nextafter(cand, -math.inf)
    return th if sum(x <= th for x in v) <= allow else None


def adopt(rows, band=BAND):
    """Science's adoption rule on the measured tune-half rows (labels: null, inj_recovered)."""
    inj = [derive(r) for r in rows if r["label"] == "inj_recovered" and "error" not in r]
    nul = [derive(r) for r in rows if r["label"] == "null" and "error" not in r]
    res = {}
    for m, direction in METRICS.items():
        if m == "recur":
            th = 1 if sum(r.get("recur", 0) for r in inj) <= math.floor(MAX_PLANTED_LOSS * len(inj)) else None
        else:
            th = threshold_at_loss([r.get(m) for r in inj], direction)
        fl = (lambda r: bool(flags(r, {m: th}))) if th is not None else (lambda r: False)
        stars = {}
        for r in nul:
            key = (r["kind"], r["kic"])
            in_band = band[0] <= r["period_days"] < band[1]
            s = stars.setdefault(key, {"band": False, "all_flagged": True})
            s["band"] |= in_band
            s["all_flagged"] &= fl(r)
        band_stars = [s for s in stars.values() if s["band"]]
        removed_band = sum(s["all_flagged"] for s in band_stars)
        planted_lost = sum(fl(r) for r in inj)
        res[m] = {"direction": direction, "threshold": th,
                  "planted_n": len(inj), "planted_lost": planted_lost,
                  "planted_loss": planted_lost / len(inj) if inj else None,
                  "null_stars": len(stars), "null_stars_removed": sum(s["all_flagged"] for s in stars.values()),
                  "band_null_stars": len(band_stars), "band_null_stars_removed": removed_band,
                  "kept": bool(th is not None and band_stars and removed_band >= MIN_NULL_REMOVED * len(band_stars))}
    return res


def _job(args):
    run, kind, kic, peaks = args
    rec = json.loads(Path(run, kind, f"{kic}.json").read_text())
    try:
        if kind in ("reflect", "scramble"):
            from src.null_w1 import transformed_curve
            curve = transformed_curve(kic, kind)
        else:
            from src.vetting_eb import curve_for
            curve = curve_for(kind, rec)
    except Exception as e:
        return [{**r, "error": f"{type(e).__name__}: {e}"} for r in peaks]
    out = []
    for r in peaks:
        peak, = [p for p in rec["periodic"]["peaks"] if p["iteration"] == r["pass_number"] - 1]
        try:
            out.append({**r, **for_peak(rec, peak, curve)})
        except Exception as e:
            out.append({**r, "error": f"{type(e).__name__}: {e}"})
    return out


def run_measure(run, koi_csv, rule_path, out, workers=4, side="tune"):
    """Measure every rule-1-surviving null and recovered-injection peak on one side. Resumable."""
    from concurrent.futures import ProcessPoolExecutor
    from src.vetting_rule import decide
    from src.vetting_tune import collect
    th = json.loads(Path(rule_path).read_text())["thresholds"]
    keep = ("label", "kind", "kic", "pass_number", "period_days", "sde", "ref", "side")
    rows = [{k: r.get(k) for k in keep} | {"list": decide(r, th)} for r in collect(run, koi_csv)
            if r["side"] == side and r["label"] in ("null", "inj_recovered") and decide(r, th) in ("main", "low")]
    done = json.loads(Path(out).read_text())["rows"] if Path(out).exists() else []
    have = {(d["kind"], d["kic"], d["pass_number"]) for d in done if "error" not in d}
    done = [d for d in done if "error" not in d]
    todo = {}
    for r in rows:
        if (r["kind"], r["kic"], r["pass_number"]) not in have:
            todo.setdefault((r["kind"], r["kic"]), []).append(r)
    jobs = [(run, k, kic, ps) for (k, kic), ps in todo.items()]
    print(f"{len(rows)} rows, {len(have)} done, {len(jobs)} stars to rebuild", flush=True)

    def save():
        Path(out).write_text(json.dumps({"check": "VET-19", "rule": rule_path, "side": side,
                                         "rows": done}, indent=1) + "\n")
    with ProcessPoolExecutor(workers) as ex:
        for res in ex.map(_job, jobs):
            done.extend(res)
            save()
            for r in res:
                print(r["label"], r["kind"], r["kic"], r.get("error") or
                      {m: r.get(m) for m in ("single_share", "drop_frac", "depth_chi2r", "recur")}, flush=True)
    save()
    return done


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("measure")
    m.add_argument("run")
    m.add_argument("koi_csv")
    m.add_argument("rule")
    m.add_argument("out")
    m.add_argument("--workers", type=int, default=4)
    a_ = sub.add_parser("adopt")
    a_.add_argument("measured")
    a_.add_argument("report")
    a = ap.parse_args()
    if a.cmd == "measure":
        run_measure(a.run, a.koi_csv, a.rule, a.out, a.workers)
    else:
        doc = json.loads(Path(a.measured).read_text())
        res = adopt(doc["rows"])
        Path(a.report).write_text(json.dumps({"check": "VET-19 adoption", "measured": a.measured,
                                              "max_planted_loss": MAX_PLANTED_LOSS,
                                              "min_null_removed_in_band": MIN_NULL_REMOVED,
                                              "band_days": list(BAND), "metrics": res}, indent=1) + "\n")
        print(json.dumps(res, indent=1))
