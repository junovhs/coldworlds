"""GATE-14: refined ephemeris for a passing peak, from per-transit mid-time fits (fixes R9's dishonest errors).

R9 scored 90/236 because the ephemeris was TLS's grid period and epoch with a Carter-formula error (median 0.37 h
against a median 2.7 h difference in 2027). This module measures each transit's mid-time on the searched curve:

  template   a unit trapezoid whose total duration and ingress fraction come from the stacked fold
             (src.vetting_eb.shape: best duration scale and g), depth by least squares on the fold
  per event  chi2 of (template x depth) against the data on a grid of offsets of +-0.6 x duration around the TLS
             prediction (step duration / 60), point scatter from the event window's out-of-transit data;
             the minimum is refined with a parabola and the 1-sigma error is sqrt(2 / curvature) (delta chi2 = 1)
  ephemeris  weighted linear fit T_n = T0 + n P over events with a clean minimum (not at the grid edge, at least
             half the in-transit points present); covariance scaled by max(1, reduced chi2) so timing scatter
             beyond the formal errors (TTVs, red noise) widens the bars instead of being ignored

Output matches src.ephemeris_check.predict: t0, period, var_t0, var_p, cov, plus the per-event times and O-C.

  python -m src.ephem_refine refine RUN EPH_JSON OUT_JSON [--workers 2]     (recovered known planets, resumable)
  python -m src.ephem_refine score RUN EPH_JSON REFINED_JSON OUT_JSON       (R9 rescored with refined ephemerides)
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np

GRID_HALF = 0.6
GRID_STEPS = 72
MIN_COVER = 0.5


def template(t, f, period, epoch, duration):
    from src.vetting_eb import _trapezoid, shape
    s = shape(t, f, period, epoch, duration)
    scale = s.get("duration_scale") or 1.0
    g = s.get("g_best") if s.get("g_best") is not None else 0.1
    depth = s.get("primary_depth")
    if not depth or depth <= 0:
        return None
    total = scale * duration
    return {"total": total, "g": g, "depth": depth, "fn": lambda dt: _trapezoid(dt, total, g)}


def event_time(t, f, tc, tpl):
    """Best mid-time near tc and its 1-sigma error, or None when the event is unusable."""
    total = tpl["total"]
    win = np.abs(t - tc) <= 1.5 * total + GRID_HALF * total
    tw, fw = t[win], f[win]
    inn = np.abs(tw - tc) <= total / 2
    expected = max(1, int(round(total / np.median(np.diff(t))))) if len(t) > 1 else 1
    if inn.sum() < max(3, MIN_COVER * expected):
        return None
    oot = np.abs(tw - tc) > total
    if oot.sum() < 6:
        return None
    sig = float(1.4826 * np.median(np.abs(fw[oot] - np.median(fw[oot])))) or float(np.std(fw[oot])) or 1e-6
    y = 1.0 - fw
    offs = np.linspace(-GRID_HALF * total, GRID_HALF * total, GRID_STEPS + 1)
    chi = np.array([np.sum((y - tpl["depth"] * tpl["fn"](tw - (tc + o))) ** 2) for o in offs]) / sig ** 2
    i = int(np.argmin(chi))
    if i == 0 or i == len(offs) - 1:
        return None
    h = offs[1] - offs[0]
    a, b, c = chi[i - 1], chi[i], chi[i + 1]
    curv = (a - 2 * b + c) / h ** 2
    if curv <= 0:
        return None
    shift = 0.5 * (a - c) / (a - 2 * b + c) * h
    return float(tc + offs[i] + shift), float(math.sqrt(2.0 / curv))


def linear(ns, ts, ss):
    ns, ts, w = np.asarray(ns, float), np.asarray(ts, float), 1 / np.asarray(ss, float) ** 2
    A = np.vstack([np.ones_like(ns), ns]).T
    cov = np.linalg.inv(A.T @ (A * w[:, None]))
    t0, p = cov @ (A.T @ (w * ts))
    resid = ts - (t0 + p * ns)
    dof = len(ns) - 2
    chi2r = float(np.sum(w * resid ** 2) / dof) if dof > 0 else 1.0
    cov = cov * max(1.0, chi2r)
    return float(t0), float(p), cov, chi2r, resid


def refine(t, f, period, epoch, duration):
    t, f = np.asarray(t, float), np.asarray(f, float)
    tpl = template(t, f, period, epoch, duration)
    if tpl is None:
        return None
    n_lo, n_hi = math.floor((t.min() - epoch) / period), math.ceil((t.max() - epoch) / period)
    ev = []
    for n in range(n_lo, n_hi + 1):
        r = event_time(t, f, epoch + n * period, tpl)
        if r:
            ev.append((n, *r))
    if len(ev) < 2:
        return None
    ns, ts, ss = zip(*ev)
    t0, p, cov, chi2r, resid = linear(ns, ts, ss)
    return {"t0": t0, "period": p, "var_t0": float(cov[0, 0]), "var_p": float(cov[1, 1]), "cov": float(cov[0, 1]),
            "chi2r": chi2r, "n_events": len(ev), "events": [{"n": n, "t": tt, "sigma": s, "o_c": float(o)}
                                                             for (n, tt, s), o in zip(ev, resid)]}


def _targets(run, eph_path):
    from src.ephemeris_check import load
    from src.transit_consistency import passes
    cat = load(eph_path)
    out = []
    for p in sorted(Path(run, "plain").glob("*.json")):
        r = json.loads(p.read_text())
        kic = int(r["archive_id"])
        if r.get("status") != "ok" or kic not in cat:
            continue
        good = [pk for pk in r["periodic"]["peaks"] if passes(pk)]
        for koi in cat[kic]:
            hit = [pk for pk in good if abs(pk["period_days"] / koi["koi_period"] - 1) <= 0.01]
            if hit and koi["koi_time0bk"] is not None:
                out.append((kic, koi["kepoi_name"], max(hit, key=lambda pk: pk["sde"])["iteration"]))
    return out


def _host(args):
    run, kic, items = args
    from src.vetting_eb import mask_prior, searched_curve
    rec = json.loads(Path(run, "plain", f"{kic}.json").read_text())
    try:
        t, f = searched_curve(kic)
    except Exception as e:
        return [{"kic": kic, "koi": k, "iteration": it, "error": f"{type(e).__name__}: {e}"} for k, it in items]
    out = []
    for koi, it in items:
        peak, = [p for p in rec["periodic"]["peaks"] if p["iteration"] == it]
        tm, fm = mask_prior(t, f, rec, it)
        try:
            e = refine(tm, fm, peak["period_days"], peak["epoch"], peak["duration_days"])
            out.append({"kic": kic, "koi": koi, "iteration": it, **(e or {"error": "no usable events"})})
        except Exception as ex:
            out.append({"kic": kic, "koi": koi, "iteration": it, "error": f"{type(ex).__name__}: {ex}"})
    return out


def run_refine(run, eph_path, out, workers=2):
    from collections import defaultdict
    from concurrent.futures import ProcessPoolExecutor
    done = json.loads(Path(out).read_text())["rows"] if Path(out).exists() else []
    have = {(d["kic"], d["koi"]) for d in done}
    by = defaultdict(list)
    for kic, koi, it in _targets(run, eph_path):
        if (kic, koi) not in have:
            by[kic].append((koi, it))
    print(f"{len(by)} hosts to rebuild", flush=True)

    def save():
        Path(out).write_text(json.dumps({"check": "GATE-14", "rows": done}, indent=1) + "\n")
    with ProcessPoolExecutor(workers) as ex:
        for res in ex.map(_host, [(run, k, v) for k, v in by.items()]):
            done.extend(res)
            save()
            for r in res:
                print(r["koi"], r.get("error") or (r["n_events"], round(r["chi2r"], 2)), flush=True)
    save()


def score_refined(run, eph_path, refined_path):
    """R9 with refined ephemerides; planets whose refinement failed keep the TLS ephemeris and are counted."""
    from src.calv_score import wilson
    from src.ephemeris_check import PASS_FRACTION, TARGET_BKJD, compare, literature, load, score
    base = score(run, eph_path)
    ref = {(r["kic"], r["koi"]): r for r in json.loads(Path(refined_path).read_text())["rows"] if "error" not in r}
    lit = {(int(r["kepid"]), r["kepoi_name"]): r for rows in load(eph_path).values() for r in rows}
    rows, fallback = [], 0
    for b in base["rows"]:
        key = (b["kic"], b["koi"])
        if key in ref:
            e = ref[key]
            rows.append({**b, "period_ours": e["period"], "refined": True, "chi2r": e["chi2r"],
                         "n_events": e["n_events"], **compare(e, literature(lit[key]))})
        else:
            fallback += 1
            rows.append({**b, "refined": False})
    k = sum(r["agree"] for r in rows)
    return {"target_bkjd": TARGET_BKJD, "n": len(rows), "agree": k, "wilson95": wilson(k, len(rows)),
            "refined": len(rows) - fallback, "fallback_tls": fallback,
            "passes": bool(rows) and k / len(rows) >= PASS_FRACTION, "rows": rows}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a1 = sub.add_parser("refine")
    for x in ("run", "eph", "out"):
        a1.add_argument(x)
    a1.add_argument("--workers", type=int, default=2)
    a2 = sub.add_parser("score")
    for x in ("run", "eph", "refined", "out"):
        a2.add_argument(x)
    a = ap.parse_args()
    if a.cmd == "refine":
        run_refine(a.run, a.eph, a.out, a.workers)
    else:
        res = score_refined(a.run, a.eph, a.refined)
        Path(a.out).write_text(json.dumps(res, indent=1) + "\n")
        print({k: v for k, v in res.items() if k != "rows"})
