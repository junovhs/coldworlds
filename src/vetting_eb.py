"""VET-14: vetting stage 2, eclipsing-binary checks for a DEC-14-passing peak (R5).

Two measurements on the star's own light curve, rebuilt as the search built it (same products, 30-min bins,
Wotan biweight 3 d), with the transits of earlier search passes masked:

  secondary   the deepest dip over orbital phases 0.2-0.8 at the primary's duration (phase-folded, so every
              cycle contributes). Its significance is calibrated on the star itself: every phase window of the
              scan is a same-width trial on the same red noise, so
                sec_snr    = (deepest dip - median dip) / (1.4826 x MAD of all scan dips)
                sec_vs_bump = deepest dip / largest brightening in the same scan (noise is symmetric, a real
                              secondary eclipse is not)
              plus sec_over_primary = secondary depth / primary depth.
  shape       a trapezoid fitted to the folded primary over a grid of total durations (0.6-1.6 x the TLS
              duration) and ingress fractions g = T12/T14 in 0..0.5 (0.5 is a V). Depth by least squares.
              Reports g_best and dchi2_v = chi2(best V, g = 0.5) - chi2(best U-ish, g <= 0.25), in units of the
              out-of-transit scatter, so > 0 favours a flat bottom.

Thresholds are NOT set here (they are among VET-06's at most 5, tuned on CAL-V tune-side stars only).

  python -m src.vetting_eb tune RUN KOI_CSV OUT_JSON [--labels fp,known] [--side tune]
"""
import argparse
import json
from pathlib import Path

import numpy as np

SEC_PHASE = (0.2, 0.8)
MAX_SCAN = 4000


def _mad(x):
    x = np.asarray(x, float)
    return float(1.4826 * np.median(np.abs(x - np.median(x))))


def _phase(t, period, epoch):
    return ((t - epoch) / period) % 1.0


def secondary(t, f, period, epoch, duration):
    t, f = np.asarray(t, float), np.asarray(f, float)
    ph = _phase(t, period, epoch)
    half = 0.5 * duration / period
    step = max(duration / (4 * period), (SEC_PHASE[1] - SEC_PHASE[0]) / MAX_SCAN)
    order = np.argsort(ph)
    ph, fs = ph[order], f[order]
    csum = np.r_[0.0, np.cumsum(fs)]
    centres = np.arange(SEC_PHASE[0], SEC_PHASE[1] + 1e-12, step)
    lo = np.searchsorted(ph, centres - half)
    hi = np.searchsorted(ph, centres + half)
    n = hi - lo
    ok = n >= 3
    if ok.sum() < 20:
        return {"sec_scan_windows": int(ok.sum()), "sec_snr": None, "sec_vs_bump": None,
                "sec_depth": None, "sec_phase": None}
    dips = 1.0 - (csum[hi[ok]] - csum[lo[ok]]) / n[ok]
    c = centres[ok]
    sigma = _mad(dips)
    med = float(np.median(dips))
    i = int(np.argmax(dips))
    bump = float(med - dips.min())
    deep = float(dips[i] - med)
    return {"sec_scan_windows": int(ok.sum()), "sec_depth": deep, "sec_phase": float(c[i]),
            "sec_snr": deep / sigma if sigma > 0 else None,
            "sec_vs_bump": deep / bump if bump > 0 else None}


def _trapezoid(dt, total, g):
    """Unit-depth trapezoid: 1 at full depth, 0 outside; g = ingress / total."""
    a = np.abs(dt)
    edge = total / 2
    ing = g * total
    shape = np.zeros_like(a)
    shape[a <= edge - ing] = 1.0
    ramp = (a > edge - ing) & (a < edge)
    if ing > 0:
        shape[ramp] = (edge - a[ramp]) / ing
    return shape


GRID_SCALE = (0.6, 0.75, 0.9, 1.0, 1.15, 1.3, 1.6)
GRID_G = tuple(np.round(np.arange(0.0, 0.501, 0.05), 3))


def shape(t, f, period, epoch, duration):
    t, f = np.asarray(t, float), np.asarray(f, float)
    dt = ((t - epoch + 0.5 * period) % period) - 0.5 * period
    win = np.abs(dt) <= 1.5 * max(GRID_SCALE) * duration
    oot = win & (np.abs(dt) > 0.5 * max(GRID_SCALE) * duration)
    inn = np.abs(dt) <= 0.5 * duration
    if inn.sum() < 4 or oot.sum() < 6:
        return {"g_best": None, "dchi2_v": None, "primary_depth": None}
    sigma = _mad(f[oot]) or float(np.std(f[oot])) or 1e-6
    y = 1.0 - f[win]
    d = dt[win]
    best = {}
    for s in GRID_SCALE:
        for g in GRID_G:
            m = _trapezoid(d, s * duration, g)
            mm = float(m @ m)
            if mm <= 0:
                continue
            depth = float(m @ y) / mm
            if depth <= 0:
                continue
            chi2 = float(np.sum((y - depth * m) ** 2)) / sigma ** 2
            if g not in best or chi2 < best[g][0]:
                best[g] = (chi2, depth, s)
    if not best:
        return {"g_best": None, "dchi2_v": None, "primary_depth": None}
    g_best = min(best, key=lambda k: best[k][0])
    u = min((best[k][0] for k in best if k <= 0.25), default=None)
    v = best.get(0.5, (None,))[0]
    return {"g_best": float(g_best), "primary_depth": best[g_best][1], "duration_scale": best[g_best][2],
            "dchi2_v": (v - u) if (u is not None and v is not None) else None,
            "shape_sigma": sigma}


def measure(t, f, period, epoch, duration):
    out = {**secondary(t, f, period, epoch, duration), **shape(t, f, period, epoch, duration)}
    pd, sd = out.get("primary_depth"), out.get("sec_depth")
    out["sec_over_primary"] = sd / pd if (pd and sd is not None and pd > 0) else None
    return out


def searched_curve(kic):
    """Concatenated binned + flattened light curve as search_host built it (streams the products)."""
    from wotan import flatten
    from src.blind_search import read_manifest_target
    from src.control_bench import TLS_BIN_DAYS, _bin
    ts, fs = [], []
    for _, lc in read_manifest_target("Kepler", kic, {}):
        t, f = np.asarray(lc.time.value, float), np.asarray(lc.flux.value, float)
        good = np.isfinite(t) & np.isfinite(f) & (f > 0)
        if np.count_nonzero(good) < 30:
            continue
        t, f = t[good], f[good] / np.median(f[good])
        tb, fb = _bin(t, f, TLS_BIN_DAYS)
        flat = flatten(tb, fb, method="biweight", window_length=3.0, break_tolerance=0.5)
        ok = np.isfinite(flat)
        ts.append(tb[ok])
        fs.append(flat[ok])
    if not ts:
        raise ValueError("No usable products")
    t, f = np.concatenate(ts), np.concatenate(fs)
    o = np.argsort(t)
    return t[o], f[o]


def mask_prior(t, f, receipt, iteration):
    """Mask what the search had removed before this pass (every earlier pass), plus later passes at a
    different period (another planet, as Kepler-460 c sits at half of b's period). A later pass at the same
    period (within 1%) stays in: it may be this signal's own secondary eclipse."""
    keep = np.ones(len(t), bool)
    this = [p for p in receipt["periodic"]["peaks"] if p["iteration"] == iteration]
    p0 = this[0]["period_days"] if this else None
    for p in receipt["periodic"]["peaks"]:
        if p["iteration"] == iteration:
            continue
        if p["iteration"] > iteration and (p0 is None or abs(p["period_days"] / p0 - 1) <= 0.01):
            continue
        dt = ((t - p["epoch"] + 0.5 * p["period_days"]) % p["period_days"]) - 0.5 * p["period_days"]
        keep &= np.abs(dt) > p["duration_days"]
    return t[keep], f[keep]


def for_peak(receipt, peak, curve=None):
    t, f = curve if curve is not None else searched_curve(int(receipt["archive_id"]))
    t, f = mask_prior(t, f, receipt, peak["iteration"])
    return measure(t, f, peak["period_days"], peak["epoch"], peak["duration_days"])


def curve_for(kind, receipt):
    """The curve the search saw: plain stars as streamed; injections with the planted signal (as CAL-20
    rebuilds it). Null receipts searched a transformed curve and are not measured here."""
    kic = int(receipt["archive_id"])
    if kind == "plain":
        return searched_curve(kic)
    if kind == "inject":
        from src.calv_mes import searched_curve as injected_curve
        return injected_curve(kic, receipt["injection"])
    raise ValueError(f"{kind}: null receipts search a transformed curve; not measured here")


def run_tune(run, koi_csv, out, labels, which):
    from src.vetting_tune import collect
    rows = [r for r in collect(run, koi_csv) if r["label"] in labels and r["side"] == which]
    done = {}
    if Path(out).exists():
        done = {(d["kind"], d["kic"], d["pass_number"]): d for d in json.loads(Path(out).read_text())["rows"]}
    curves = {}
    res = []
    for r in rows:
        key = (r["kind"], r["kic"], r["pass_number"])
        if key in done:
            res.append(done[key])
            continue
        rec = json.loads(Path(run, r["kind"], f"{r['kic']}.json").read_text())
        peak, = [p for p in rec["periodic"]["peaks"] if p["iteration"] == r["pass_number"] - 1]
        row = {k: r.get(k) for k in ("label", "kind", "kic", "pass_number", "period_days", "sde", "ref", "side")}
        try:
            ck = (r["kind"], r["kic"])
            if ck not in curves:
                curves = {ck: curve_for(r["kind"], rec)}   # keep one star's curve at a time
            row.update(for_peak(rec, peak, curves[ck]))
        except Exception as e:   # recorded, never silently dropped
            row["error"] = f"{type(e).__name__}: {e}"
        res.append(row)
        Path(out).write_text(json.dumps({"labels": sorted(labels), "side": which, "rows": res}, indent=1) + "\n")
        print(row["label"], row["kic"], row.get("ref"), {k: row.get(k) for k in
              ("sec_snr", "sec_vs_bump", "sec_over_primary", "g_best", "dchi2_v")}, flush=True)
    Path(out).write_text(json.dumps({"labels": sorted(labels), "side": which, "rows": res}, indent=1) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["tune"])
    ap.add_argument("run")
    ap.add_argument("koi_csv")
    ap.add_argument("out")
    ap.add_argument("--labels", default="fp,known")
    ap.add_argument("--side", default="tune")
    a = ap.parse_args()
    run_tune(a.run, a.koi_csv, a.out, set(a.labels.split(",")), a.side)
