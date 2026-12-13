"""HOSTS-04 (DEC-29 6D): orbital-alias elimination for sparse transit trains.

Given the times of m >= 2 observed transit-like events on one star, which periods are possible, which further
transits would each period have put inside the observed data, and would we have seen them?

1. Enumerate: with t_1 < ... < t_m and span D = t_m - t_1, every period consistent with all events being
   transits of one planet is P = D / n for an integer n (P <= D; P >= P_MIN), kept when every event lies within
   its timing tolerance of an integer cycle (tolerance = TOL_DURATIONS x duration + TTV_DAYS). Period and epoch
   are then refined by least squares on (cycle, time).
2. Predict: every epoch t0 + kP inside the light curve's span that is not one of the observed events.
3. Look: at each predicted epoch, the local box SNR of the data itself (the best centre within the timing
   tolerance). SNR >= DET_SNR there means a transit is present: the alias gains an event, no penalty.
   Fewer than MIN_COVERAGE of the expected in-transit points means no data: uninformative (q = 0).
4. Detectability: q_j = fraction of N_DRAWS injections of the transit at that epoch (depth drawn from the
   observed events' depth and its error, timing from the tolerance, duration +-10%) that the same local test
   recovers (SNR >= DET_SNR at the injected centre). The local noise is the robust scatter of same-width box means
   in the surrounding data, so red noise counts.
5. P(no detections | alias) = prod_j (1 - q_j) over predicted epochs with data and no transit present. An alias
   is "disfavoured" below DISFAVOUR (1%, DEC-29); otherwise it survives. A unique period is never declared while
   more than one alias survives.

Disclosed simplifications: box transit shape (the joint transit fit comes with the dossier, HOSTS-03); the
predicted epochs' q_j are treated as independent (they sit months apart); TESS coverage is a later step.
"""
import math

import numpy as np

P_MIN = 30.0
TOL_DURATIONS = 0.25
TTV_DAYS = 0.1
DET_SNR = 3.0
MIN_COVERAGE = 0.5
N_DRAWS = 200
DISFAVOUR = 0.01
LOCAL_DURATIONS = 10
BIN_DAYS = 0.0204   # Kepler long cadence, the expected-points scale


def enumerate_aliases(events, duration, p_min=P_MIN, tol=None):
    """events: observed mid-times (days). Returns [{period, epoch, cycles, max_resid}] longest period first."""
    t = np.sort(np.asarray(events, float))
    if t.size < 2:
        raise ValueError("need at least two events")
    tol = TOL_DURATIONS * duration + TTV_DAYS if tol is None else tol
    span = t[-1] - t[0]
    out = []
    for n in range(1, int(span // p_min) + 1):
        p = span / n
        k = np.round((t - t[0]) / p)
        if len(set(k)) < t.size:
            continue
        a = np.vstack([np.ones_like(k), k]).T
        (t0, pf), *_ = np.linalg.lstsq(a, t, rcond=None)
        resid = t - (t0 + pf * k)
        if np.all(np.abs(resid) <= tol):
            out.append({"period": float(pf), "epoch": float(t0), "cycles": [int(x) for x in k],
                        "max_resid": float(np.max(np.abs(resid)))})
    return out


class Local:
    """The data around one centre, with its baseline and box-mean noise measured once.
    Noise comes from same-width box means outside |t - centre| <= duration + tol (so injected and searched boxes
    never enter it): red noise counts."""

    def __init__(self, t, f, centre, duration, tol):
        lo, hi = np.searchsorted(t, [centre - LOCAL_DURATIONS * duration, centre + LOCAL_DURATIONS * duration])
        self.t, self.f, self.c, self.d = t[lo:hi], f[lo:hi], centre, duration
        self.expected = duration / BIN_DAYS
        out = np.abs(self.t - centre) > duration + tol
        self.base = self.sig = None
        if out.sum() < 3 * MIN_COVERAGE * self.expected:
            return
        to, fo = self.t[out], self.f[out]
        self.base = float(np.median(fo))
        half = duration / 2
        edges = np.arange(to.min(), to.max(), duration)
        idx = np.digitize(to, edges)
        means = [fo[idx == i].mean() for i in np.unique(idx) if (idx == i).sum() >= MIN_COVERAGE * self.expected]
        if len(means) >= 5:
            means = np.asarray(means)
            sig = 1.4826 * np.median(np.abs(means - np.median(means)))
            self.sig = float(sig) if sig > 0 else None

    def snr(self, centre, width=None, f=None):
        """Box SNR at `centre` (None when the box lacks coverage or there is no noise estimate)."""
        w = self.d if width is None else width
        f = self.f if f is None else f
        m = np.abs(self.t - centre) <= w / 2
        if self.sig is None or m.sum() < MIN_COVERAGE * w / BIN_DAYS:
            return None
        return (self.base - float(f[m].mean())) / self.sig


def present_snr(t, f, centre, duration, tol, loc=None):
    """Best local box SNR within +-tol of a predicted centre (searching the timing window)."""
    loc = loc or Local(t, f, centre, duration, tol)
    best = None
    for c in np.arange(centre - tol, centre + tol + 1e-9, max(duration / 8, BIN_DAYS)):
        s = loc.snr(c)
        if s is not None and (best is None or s > best):
            best = s
    return best


def detect_probability(t, f, centre, duration, depth, depth_err, tol, rng, n=N_DRAWS, loc=None):
    """q_j: share of injected transits at `centre` that the local test recovers."""
    loc = loc or Local(t, f, centre, duration, tol)
    if loc.sig is None:
        return 0.0
    hits = 0
    for _ in range(n):
        d = max(rng.normal(depth, depth_err), 0.0)
        c = centre + rng.uniform(-tol, tol)
        w = duration * rng.uniform(0.9, 1.1)
        g = loc.f.copy()
        g[np.abs(loc.t - c) <= w / 2] -= d
        s = loc.snr(c, w, g)
        hits += s is not None and s >= DET_SNR
    return hits / n


def judge(t, f, events, duration, depth, depth_err, seed=0, p_min=P_MIN):
    """Every alias with its predicted epochs, q_j, P(no detections | alias) and status."""
    t, f = np.asarray(t, float), np.asarray(f, float)
    o = np.argsort(t)
    t, f = t[o], f[o]
    rng = np.random.default_rng(seed)
    tol = TOL_DURATIONS * duration + TTV_DAYS
    res = []
    for a in enumerate_aliases(events, duration, p_min, tol):
        p, t0 = a["period"], a["epoch"]
        ks = range(math.ceil((t.min() - t0) / p - 1e-9), math.floor((t.max() - t0) / p + 1e-9) + 1)
        preds, logp, present = [], 0.0, 0
        for k in ks:
            if k in a["cycles"]:
                continue
            c = t0 + k * p
            if c < t.min() or c > t.max():
                continue
            loc = Local(t, f, c, duration, tol)
            s_obs = present_snr(t, f, c, duration, tol, loc)
            row = {"cycle": k, "epoch": c, "observed_snr": s_obs}
            if s_obs is None:
                row.update(state="no data", q=0.0)
            elif s_obs >= DET_SNR:
                row.update(state="present", q=None)
                present += 1
            else:
                q = detect_probability(t, f, c, duration, depth, depth_err, tol, rng, loc=loc)
                row.update(state="absent", q=q)
                logp += math.log(max(1 - q, 1e-300))
            preds.append(row)
        pnd = math.exp(logp)
        res.append({**a, "predicted": preds, "n_present": present,
                    "n_absent": sum(r["state"] == "absent" for r in preds),
                    "n_no_data": sum(r["state"] == "no data" for r in preds),
                    "p_no_detections": pnd, "status": "disfavoured" if pnd < DISFAVOUR else "surviving"})
    return res


def next_transits(alias, after, n=3, period_err=None):
    """Next n epochs after `after` (same time system), with a 1-sigma window from the period error."""
    p, t0 = alias["period"], alias["epoch"]
    k0 = math.ceil((after - t0) / p)
    span = max(alias["cycles"]) or 1
    sp = period_err if period_err is not None else (TOL_DURATIONS * 0.5 + TTV_DAYS) / span
    return [{"cycle": k, "epoch": t0 + k * p, "sigma": abs(k) * sp} for k in range(k0, k0 + n)]


# --- validation on CAL-V planted planets (HOSTS-04 check) ------------------------------------------------------
def event_depths(t, f, events, duration, tol):
    d = []
    for c in events:
        loc = Local(t, f, c, duration, tol)
        if loc.sig is not None:
            m = np.abs(loc.t - c) <= duration / 2
            if m.sum() >= MIN_COVERAGE * loc.expected:
                d.append(loc.base - float(loc.f[m].mean()))
    return d


def _planted_one(args):
    import json
    from pathlib import Path
    from src.calv_mes import searched_curve
    from src.transit_consistency import passes
    path, seed = args
    rec = json.loads(Path(path).read_text())
    inj = rec["injection"]
    peak = next(pk for pk in rec["periodic"]["peaks"] if passes(pk)
                and abs(pk["period_days"] / inj["period_days"] - 1) <= 0.01)
    events = [w["epoch"] for w in peak["windows"] if w.get("cadences", 0) > 0]
    dur = float(peak["duration_days"])
    t, f = searched_curve(int(rec["archive_id"]), inj)
    tol = TOL_DURATIONS * dur + TTV_DAYS
    d = event_depths(t, f, events, dur, tol)
    depth = float(np.mean(d)) if d else float(peak["depth"])
    err = max(float(np.std(d) / math.sqrt(len(d))) if len(d) > 1 else 0.0, depth / 5)
    res = judge(t, f, events, dur, depth, err, seed=seed)
    truth = [a for a in res if abs(a["period"] / inj["period_days"] - 1) <= 0.01]
    return {"kic": int(rec["archive_id"]), "planted_period": inj["period_days"], "events": events,
            "duration": dur, "depth": depth, "depth_err": err, "n_aliases": len(res),
            "true_alias_found": bool(truth), "true_alias_status": truth[0]["status"] if truth else None,
            "n_disfavoured": sum(a["status"] == "disfavoured" for a in res),
            "n_surviving": sum(a["status"] == "surviving" for a in res),
            "aliases": [{k: a[k] for k in ("period", "status", "p_no_detections", "n_absent", "n_present",
                                           "n_no_data")} for a in res]}


def planted(calv_run, out, n=12, workers=4):
    """Recovered tune-side CAL-V injections with 3-5 transits with data, in sha256 order, first n."""
    import hashlib
    import json
    from concurrent.futures import ProcessPoolExecutor
    from pathlib import Path
    from src.transit_consistency import passes
    from src.vetting_tune import side
    picks = []
    for p in sorted(Path(calv_run, "inject").glob("*.json"),
                    key=lambda p: hashlib.sha256(p.stem.encode()).hexdigest()):
        if side(int(p.stem)) != "tune":
            continue
        r = json.loads(p.read_text())
        if r.get("status") != "ok" or not 3 <= r["injection"]["transits_with_data"] <= 5:
            continue
        per = r["injection"]["period_days"]
        if any(passes(pk) and abs(pk["period_days"] / per - 1) <= 0.01 for pk in r["periodic"]["peaks"]):
            picks.append(str(p))
        if len(picks) == n:
            break
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_planted_one, [(p, i) for i, p in enumerate(picks)]))
    s = {"check": "HOSTS-04 planted", "n": len(rows),
         "true_period_survives": sum(r["true_alias_status"] == "surviving" for r in rows),
         "true_period_enumerated": sum(r["true_alias_found"] for r in rows),
         "planets_with_an_alias_ruled_out": sum(r["n_disfavoured"] > 0 for r in rows),
         "planets_with_unique_period": sum(r["n_surviving"] == 1 for r in rows), "rows": rows}
    Path(out).write_text(json.dumps(s, indent=1) + "\n")
    return s


if __name__ == "__main__":
    import argparse
    import json
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["planted"])
    ap.add_argument("calv_run")
    ap.add_argument("out")
    ap.add_argument("--n", type=int, default=12)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    s = planted(a.calv_run, a.out, a.n, a.workers)
    print(json.dumps({k: v for k, v in s.items() if k != "rows"}, indent=1))
