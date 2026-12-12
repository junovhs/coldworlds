"""CAL-26: are the R1 misses that measure far below their catalogue SNR smeared by timing variations?

CAL-29 (src/r1_misses.py) measured each missed planet's MES on the searched curve at the catalogue's linear
ephemeris. 25 misses came out under 0.4x their catalogue SNR. If a planet's transits wander (TTVs, or a linear
ephemeris that drifts over four years), a fixed-period fold averages the dip with flat data and the search, which
assumes strict periodicity, loses it.

For each planet, on the same curve (other KOIs on the host masked at 2x duration, as CAL-29 did):

  linear_mes    duration-scale MES at the catalogue ephemeris (src.calv_mes.duration_noise)
  aligned_mes   each transit's box depth taken at its best offset within +-WINDOW around the linear prediction,
                stacked: mean depth / sigma_dur * sqrt(n). Free offsets inflate this even in pure noise, so
  null_mes      the same alignment at NULL_PHASES (0.25, 0.5, 0.75 of a period away from the transits): noise
                that was allowed the same freedom. Reported as the median and maximum of the three.
  offsets_h     best per-transit offsets (hours); the O-C a TTV catalogue would show
  own_clipped   fraction of the planet's own in-transit points removed by the sibling masks

Cause, in order: `mask_overlap` if own_clipped >= 0.25; `ttv_smeared` if aligned_mes >= 10 and exceeds the
largest null by >= 3 (and the offset scatter is at least half a duration); `faint` if aligned_mes and linear_mes
are both < 10 and within the null band (honestly below design sensitivity on our curve); otherwise `unexplained`.

  python -m src.r1_ttv_check MEASURED_JSON CATALOG OUT_JSON [--koi K1 K2 ...] [--workers 8]
  python -m src.r1_ttv_check report OUT_JSON OUT_MD
"""
import json
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

WINDOW_D = 0.75           # +- search half-width per transit (Kepler-51 / Kepler-289 class TTVs are hours)
STEP_FRAC = 0.1           # offset step, in durations
NULL_PHASES = (0.25, 0.5, 0.75)
SUSPECT = ["K00581.02", "K00593.02", "K00593.03", "K00620.03", "K01353.02", "K01353.03", "K01805.02", "K01832.03",
           "K01837.01", "K01989.01", "K02012.01", "K02012.02", "K02078.02", "K02094.01", "K02094.02", "K02172.02",
           "K02311.03", "K03288.01", "K03398.02", "K03975.01", "K04015.01", "K04054.01", "K04103.01", "K04356.01",
           "K05581.01"]


def _mad(x):
    return float(1.4826 * np.median(np.abs(x - np.median(x)))) if len(x) else 0.0


def sigma_dur(t, f, dur):
    idx = np.floor((t - t[0]) / dur).astype(int)
    _, inv, cnt = np.unique(idx, return_inverse=True, return_counts=True)
    means = np.bincount(inv, f) / cnt
    full = cnt >= 0.8 * np.median(cnt)
    return _mad(means[full])


def aligned(t, f, period, t0, dur, window=WINDOW_D, min_cover=0.5):
    """Per-transit best-offset box depths around t0 + n*period. Returns (depths, offsets_days)."""
    n_lo, n_hi = int(np.floor((t[0] - t0) / period)) - 1, int(np.ceil((t[-1] - t0) / period)) + 1
    step = max(dur * STEP_FRAC, 0.005)
    offs = np.arange(-window, window + step / 2, step)
    depths, best = [], []
    for n in range(n_lo, n_hi + 1):
        tc = t0 + n * period
        lo, hi = np.searchsorted(t, [tc - window - dur, tc + window + dur])
        if hi - lo < 5:
            continue
        tw, fw = t[lo:hi], f[lo:hi]
        cad = np.median(np.diff(tw)) if len(tw) > 1 else 0.0204
        need = max(2, int(min_cover * dur / cad))
        top, top_o = None, None
        for o in offs:
            inn = np.abs(tw - tc - o) <= dur / 2
            if inn.sum() < need:
                continue
            d = 1.0 - float(np.mean(fw[inn]))
            if top is None or d > top:
                top, top_o = d, o
        if top is not None:
            depths.append(top)
            best.append(top_o)
    return np.array(depths), np.array(best)


def own_clipped(t, period, t0, dur, others):
    phase = (t - t0 + period / 2) % period - period / 2
    intr = np.abs(phase) <= dur / 2
    if not intr.any():
        return None
    keep = np.ones(intr.sum(), bool)
    for o in others:
        dt = (t[intr] - o["t0"] + o["period"] / 2) % o["period"] - o["period"] / 2
        keep &= np.abs(dt) > o["duration_days"]
    return float(1 - keep.mean())


def diagnose(t, f, p, others):
    from src.calv_mes import duration_noise
    period, t0, dur = p["period"], p["t0"], p["duration_hours"] / 24.0
    clipped = own_clipped(t, period, t0, dur, others)
    keep = np.ones(len(t), bool)
    for o in others:
        dt = (t - o["t0"] + o["period"] / 2) % o["period"] - o["period"] / 2
        keep &= np.abs(dt) > o["duration_days"]
    t, f = t[keep], f[keep]
    lin = duration_noise(t, f, {"period_days": period, "epoch": t0, "duration_hours": p["duration_hours"]})
    sd = sigma_dur(t, f, dur)

    def mes(t0x):
        d, o = aligned(t, f, period, t0x, dur)
        return (float(np.mean(d) / sd * np.sqrt(len(d))) if len(d) and sd > 0 else 0.0), d, o

    a_mes, d, o = mes(t0)
    nulls = [mes(t0 + ph * period)[0] for ph in NULL_PHASES]
    return {"linear_mes": lin["mes"], "aligned_mes": a_mes, "null_mes": nulls, "transits": int(len(d)),
            "offsets_h": [round(float(x) * 24, 2) for x in o], "offset_rms_h": float(np.std(o) * 24) if len(o) else None,
            "own_clipped": clipped, "duration_h": p["duration_hours"]}


def cause(r):
    if r.get("error"):
        return "error"
    if (r["own_clipped"] or 0) >= 0.25:
        return "mask_overlap"
    top_null = max(r["null_mes"]) if r["null_mes"] else 0.0
    if r["aligned_mes"] >= 10 and r["aligned_mes"] - top_null >= 3 and (r["offset_rms_h"] or 0) >= 0.5 * r["duration_h"]:
        return "ttv_smeared"
    if r["aligned_mes"] < 10 and r["linear_mes"] < 10 and r["aligned_mes"] <= top_null + 3:
        return "faint"
    return "unexplained"


def _host(args):
    kic, planets, others = args
    from src.vetting_eb import searched_curve
    try:
        t, f = searched_curve(kic)
    except Exception as e:
        return [{**p, "error": f"{type(e).__name__}: {e}"} for p in planets]
    out = []
    for p in planets:
        oth = [o for o in others if o["name"].split()[0] != p["koi"]]
        try:
            r = {**p, **diagnose(t, f, p, oth)}
        except Exception as e:
            r = {**p, "error": f"{type(e).__name__}: {e}"}
        r["cause"] = cause(r)
        out.append(r)
    return out


def run(measured, catalog, out, kois=None, workers=8):
    rows = json.loads(Path(measured).read_text())["rows"]
    want = set(kois or SUSPECT)
    cat = [r for r in json.loads(Path(catalog).read_text())["rows"]
           if r["source"] == "koi" and r.get("period") and r.get("duration_days") and r.get("t0") is not None]
    by_host = defaultdict(list)
    for r in rows:
        if r["koi"] in want:
            by_host[r["kic"]].append({k: r[k] for k in ("kic", "koi", "period", "t0", "duration_hours", "koi_model_snr", "mes")})
    jobs = [(kic, ps, [c for c in cat if c["kepid"] == kic]) for kic, ps in sorted(by_host.items())]
    res = []
    with ProcessPoolExecutor(workers) as ex:
        for part in ex.map(_host, jobs):
            res.extend(part)
    doc = {"schema": "coldworlds.r1-ttv-check.v1", "window_d": WINDOW_D, "null_phases": list(NULL_PHASES),
           "rows": sorted(res, key=lambda r: r["koi"])}
    Path(out).write_text(json.dumps(doc, indent=1) + "\n")
    return doc


def report(doc):
    from collections import Counter
    c = Counter(r["cause"] for r in doc["rows"])
    L = ["# CAL-26: timing check on the R1 misses that measure far below their catalogue SNR", "",
         "Each transit's box depth is taken at its best offset within +-%.2f d of the linear catalogue ephemeris "
         "and stacked (aligned MES); the same freedom at %s of a period away gives the null. Produced by "
         "`python -m src.r1_ttv_check`." % (doc["window_d"], ", ".join(map(str, doc["null_phases"]))), "",
         "Causes: " + ", ".join(f"{k} {v}" for k, v in sorted(c.items())) + ".", "",
         "| KOI | KIC | Period (d) | Catalogue SNR | Linear MES | Aligned MES | Null MES (max) | Offset rms (h) | "
         "Duration (h) | Own transit masked | Cause |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in doc["rows"]:
        if r.get("error"):
            L.append(f"| {r['koi']} | {r['kic']} | {r['period']:.1f} | | | | | | | | error: {r['error'][:60]} |")
            continue
        L.append(f"| {r['koi']} | {r['kic']} | {r['period']:.1f} | {r['koi_model_snr']} | {r['linear_mes']:.1f} | "
                 f"{r['aligned_mes']:.1f} | {max(r['null_mes']):.1f} | {r['offset_rms_h'] or 0:.1f} | "
                 f"{r['duration_h']:.1f} | {100 * (r['own_clipped'] or 0):.0f}% | {r['cause']} |")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "report":
        Path(a[2]).write_text(report(json.loads(Path(a[1]).read_text())))
    else:
        kois = a[a.index("--koi") + 1:] if "--koi" in a else None
        w = int(a[a.index("--workers") + 1]) if "--workers" in a else 8
        if kois and "--workers" in kois:
            kois = kois[:kois.index("--workers")]
        doc = run(a[0], a[1], a[2], kois, w)
        print({r["koi"]: r["cause"] for r in doc["rows"]})
