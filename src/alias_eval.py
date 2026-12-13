"""HOSTS-05 / HOSTS-22: preregistered evaluation harness for the orbital-alias engines (paired v1 vs v2).

Protocol: docs/orders/HOSTS-05-PREREG.md. This module builds near-threshold test systems deterministically from a
split name and an index, measures their events the way a search would (per event, search-selected, with timing
and depth read from the flux, not from the planted ephemeris), runs both engines on identical inputs, and scores
each system. The development split may be looked at freely; the evaluation split is generated only for the single
preregistered look.

A system (all draws from a seed derived from sha256("HOSTS05|<split>|<index>"), so splits never share a seed):
- Kepler-like time grid: 0-1,470 d at 29.4 min, ~1 d gaps every quarter (93 d) and month (31 d); with
  probability P_LOST_MODULE one quarter in four is lost (a failed CCD module).
- Noise: white per-cadence scatter plus AR(1) red noise (time scale 0.2-2 d, amplitude 0-RED_MAX of the white).
- Planet: period log-uniform in P_RANGE, duration from a solar-like star with an impact-parameter factor, a
  trapezoid shape (the engines use a box), sinusoidal timing variation of amplitude up to TTV_MAX.
- Depth: per-event SNR drawn uniform in SNR_RANGE, measured against the realised box-mean noise.
- Events: each planted transit with data is measured within a search window around the linear ephemeris
  (half-width 0.5 x duration + 0.1 d): best box SNR over the window gives its time. It is selected when that SNR
  is >= SELECT_SNR. Transits with data that fail selection stay in the flux as genuinely missed events. With
  probability P_WITHHOLD (and >= 3 selected) one selected event is withheld at random and also stays in the flux.
- The engines receive the selected times and a duration estimate (true x U(0.8, 1.2)); both get the same depth
  and depth error (v2's measured_depth over the selected events, which is biased deep near threshold).

A system is evaluable when >= 2 events are selected. Scoring per engine: the true period is "lost" when no
enumerated alias lies within 1% of it (lost at enumeration) or its alias is disfavoured (lost on evidence).
"""
import hashlib
import json
import math
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

SPAN = 1470.0
CADENCE = 0.0204
P_RANGE = (200.0, 730.0)
SNR_RANGE = (3.0, 5.0)
SELECT_SNR = 3.0
P_WITHHOLD = 0.3
P_LOST_MODULE = 0.2
RED_MAX = 0.3
TTV_MAX = 0.1
STRESS_TTV = (0.1, 0.3)
TRUE_MATCH = 0.01
SPLITS = ("dev", "eval", "stress")
PROTOCOL = "HOSTS-05-PREREG v1"


def seed_for(split, index):
    if split not in SPLITS:
        raise ValueError(split)
    return int(hashlib.sha256(f"HOSTS05|{split}|{index}".encode()).hexdigest()[:16], 16)


def _time_grid(rng):
    t = np.arange(0.0, SPAN, CADENCE)
    keep = np.ones(t.size, bool)
    for start in np.arange(0.0, SPAN, 31.0):          # monthly downlinks (~1 d)
        keep &= ~((t >= start) & (t < start + 1.0))
    if rng.random() < P_LOST_MODULE:                   # one quarter in four lost
        q0 = int(rng.integers(4))
        for q in range(q0, int(SPAN // 93) + 1, 4):
            keep &= ~((t >= 93.0 * q) & (t < 93.0 * (q + 1)))
    return t[keep]


def _red(rng, t, tau, amp):
    if amp <= 0:
        return np.zeros(t.size)
    phi = math.exp(-CADENCE / tau)
    e = rng.normal(0, amp * math.sqrt(1 - phi ** 2), t.size)
    r = np.empty(t.size)
    r[0] = rng.normal(0, amp)
    dt = np.diff(t)
    for i in range(1, t.size):                         # gaps decorrelate
        a = phi if dt[i - 1] < 1.5 * CADENCE else math.exp(-dt[i - 1] / tau)
        r[i] = a * r[i - 1] + (e[i] if a == phi else rng.normal(0, amp * math.sqrt(1 - a ** 2)))
    return r


def _box_sigma(t, f, width):
    edges = np.arange(t.min(), t.max(), width)
    idx = np.digitize(t, edges)
    counts = np.bincount(idx)
    sums = np.bincount(idx, weights=f)
    ok = counts >= 0.5 * width / CADENCE
    means = sums[ok] / counts[ok]
    return float(1.4826 * np.median(np.abs(means - np.median(means))))


def _trapezoid(t, centre, duration, depth):
    x = np.abs(t - centre)
    ing = 0.1 * duration
    return np.where(x <= duration / 2 - ing, depth,
                    np.where(x <= duration / 2, depth * (duration / 2 - x) / ing, 0.0))


def make_system(split, index):
    """The planted system and its search-selected events (deterministic in split and index)."""
    rng = np.random.default_rng(seed_for(split, index))
    t = _time_grid(rng)
    white = 1e-4
    tau = float(rng.uniform(0.2, 2.0))
    red_ratio = float(rng.uniform(0, RED_MAX))
    noise = rng.normal(0, white, t.size) + _red(rng, t, tau, red_ratio * white)
    period = float(math.exp(rng.uniform(*np.log(P_RANGE))))
    duration = float(0.54 * (period / 365.0) ** (1 / 3) * rng.uniform(0.4, 1.0))
    epoch = float(rng.uniform(0, period))
    ttv_amp = float(rng.uniform(*STRESS_TTV) if split == "stress" else rng.uniform(0, TTV_MAX))
    ttv_per = float(rng.uniform(2.0, 8.0))           # in orbits
    ttv_phase = float(rng.uniform(0, 2 * math.pi))
    snr = float(rng.uniform(*SNR_RANGE))
    sig_box = _box_sigma(t, noise, duration)
    depth = snr * sig_box
    centres = []
    k = 0
    while epoch + k * period <= SPAN:
        centres.append(epoch + k * period + ttv_amp * math.sin(2 * math.pi * k / ttv_per + ttv_phase))
        k += 1
    f = 1.0 + noise
    for c in centres:
        f -= _trapezoid(t, c, duration, depth)
    # search-selected per-event measurement around the linear ephemeris
    from src.alias_engine import Local
    half = 0.5 * duration + 0.1
    measured = []
    for k, c in enumerate(centres):
        lin = epoch + k * period
        loc = Local(t, f, lin, duration, half)
        if loc.sig is None:
            measured.append({"cycle": k, "planted": c, "state": "no data"})
            continue
        best = None
        for g in np.arange(lin - half, lin + half + 1e-9, max(duration / 8, CADENCE)):
            s = loc.snr(g)
            if s is not None and (best is None or s > best[1]):
                best = (float(g), float(s))
        if best is None:
            measured.append({"cycle": k, "planted": c, "state": "no data"})
            continue
        measured.append({"cycle": k, "planted": c, "time": best[0], "snr": best[1],
                         "state": "selected" if best[1] >= SELECT_SNR else "missed"})
    sel = [m for m in measured if m["state"] == "selected"]
    if len(sel) >= 3 and rng.random() < P_WITHHOLD:
        sel[int(rng.integers(len(sel)))]["state"] = "withheld"
    events = [m["time"] for m in measured if m["state"] == "selected"]
    dur_est = float(duration * rng.uniform(0.8, 1.2))
    return {"split": split, "index": index, "seed": seed_for(split, index), "t": t, "f": f,
            "period": period, "duration": duration, "duration_est": dur_est, "epoch": epoch, "depth": depth,
            "snr": snr, "sigma_box": sig_box, "red_ratio": red_ratio, "red_tau": tau, "ttv_amp": ttv_amp,
            "coverage": float(t.size * CADENCE / SPAN), "measured": measured, "events": events}


def _score(aliases, period):
    true = [a for a in aliases if abs(a["period"] / period - 1) <= TRUE_MATCH]
    wrong = [a for a in aliases if a not in true]
    surv = [a for a in aliases if a["status"] == "surviving"]
    true_ok = bool(true) and any(a["status"] == "surviving" for a in true)
    testable = [a for a in wrong if a["n_absent"] + a["n_present"] > 0]
    return {"n_aliases": len(aliases), "true_enumerated": bool(true),
            "true_lost": not true_ok,
            "true_lost_at": None if true_ok else ("enumeration" if not true else "evidence"),
            "n_wrong": len(wrong), "n_wrong_testable": len(testable),
            "n_wrong_disfavoured": sum(a["status"] == "disfavoured" for a in wrong),
            "n_surviving": len(surv),
            "unique_correct": len(surv) == 1 and true_ok,
            "unique_incorrect": len(surv) == 1 and not true_ok,
            "unresolved": len(surv) > 1,
            "true_ln_bf": (true[0].get("ln_bayes_factor") if true else None),
            "true_p_no_det": (true[0].get("p_no_detections") if true else None)}


def evaluate(split, index, engines=("v1", "v2")):
    from src import alias_engine as v2
    from src import alias_engine_v1 as v1
    s = make_system(split, index)
    row = {k: v for k, v in s.items() if k not in ("t", "f", "measured")}
    st = [m["state"] for m in s["measured"]]
    row.update(n_planted=len(st), n_no_data=st.count("no data"), n_selected=st.count("selected"),
               n_missed=st.count("missed"), n_withheld=st.count("withheld"),
               evaluable=len(s["events"]) >= 2)
    if not row["evaluable"]:
        return row
    tol = v2.TOL_DURATIONS * s["duration_est"] + v2.TTV_DAYS
    depth, depth_err = v2.measured_depth(s["t"], s["f"], s["events"], s["duration_est"], tol)
    row.update(measured_depth=depth, measured_depth_err=depth_err)
    if depth is None:
        row["evaluable"] = False
        return row
    for name in engines:
        t0 = time.time()
        if name == "v2":
            al = v2.judge(s["t"], s["f"], s["events"], s["duration_est"], depth, depth_err)
        else:
            al = v1.judge(s["t"], s["f"], s["events"], s["duration_est"], depth, depth_err, seed=s["seed"] % 2**32)
        row[name] = {**_score(al, s["period"]), "seconds": round(time.time() - t0, 2)}
    return row


def _eval_one(args):
    return evaluate(*args)


def summarise(rows):
    ev = [r for r in rows if r["evaluable"]]
    out = {"systems_generated": len(rows), "evaluable": len(ev)}
    for name in ("v1", "v2"):
        rs = [r[name] for r in ev if name in r]
        if not rs:
            continue
        nw = sum(r["n_wrong"] for r in rs)
        nt = sum(r["n_wrong_testable"] for r in rs)
        nd = sum(r["n_wrong_disfavoured"] for r in rs)
        out[name] = {
            "true_lost": sum(r["true_lost"] for r in rs),
            "true_lost_enumeration": sum(r["true_lost_at"] == "enumeration" for r in rs),
            "true_lost_evidence": sum(r["true_lost_at"] == "evidence" for r in rs),
            "wrong_aliases": nw, "wrong_testable": nt, "wrong_disfavoured": nd,
            "wrong_rejection_rate_testable": nd / nt if nt else None,
            "systems_with_a_wrong_alias_rejected": sum(r["n_wrong_disfavoured"] > 0 for r in rs),
            "unique_correct": sum(r["unique_correct"] for r in rs),
            "unique_incorrect": sum(r["unique_incorrect"] for r in rs),
            "unresolved": sum(r["unresolved"] for r in rs),
            "seconds": round(sum(r["seconds"] for r in rs), 1)}
    # strata (preregistered reporting bins)
    def bins(key, edges):
        res = []
        for lo, hi in zip(edges[:-1], edges[1:]):
            sub = [r for r in ev if lo <= r[key] < hi]
            res.append({"bin": [lo, hi], "n": len(sub),
                        **{f"{n}_true_lost": sum(r[n]["true_lost"] for r in sub if n in r) for n in ("v1", "v2")},
                        **{f"{n}_wrong_disfavoured": sum(r[n]["n_wrong_disfavoured"] for r in sub if n in r)
                           for n in ("v1", "v2")},
                        "wrong_testable": sum(r["v2"]["n_wrong_testable"] for r in sub if "v2" in r)})
        return res
    out["by_snr"] = bins("snr", [3.0, 3.5, 4.0, 4.5, 5.0001])
    out["by_red_ratio"] = bins("red_ratio", [0.0, 0.1, 0.2, RED_MAX + 1e-9])
    out["by_ttv_amp"] = bins("ttv_amp", [0.0, 0.05, 0.1 + 1e-9, 0.3 + 1e-9])
    out["by_coverage"] = bins("coverage", [0.0, 0.8, 0.9, 1.01])
    out["by_events"] = bins("n_selected", [2, 3, 4, 10])
    return out


def run(split, n, out, workers=8, start=0):
    if split == "eval" and not Path(out).name.startswith("eval-look"):
        raise SystemExit("the evaluation split is opened only by the preregistered look (out must be eval-look*.json)")
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_eval_one, [(split, i) for i in range(start, start + n)]))
    s = {"protocol": PROTOCOL, "split": split, "start": start, "n": n, "summary": summarise(rows), "rows": rows}
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(s, indent=1, default=float) + "\n")
    return s


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("split", choices=SPLITS)
    ap.add_argument("out")
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    s = run(a.split, a.n, a.out, a.workers, a.start)
    print(json.dumps(s["summary"], indent=1))
