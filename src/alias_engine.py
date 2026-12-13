"""HOSTS-04 / HOSTS-06 (DEC-29 6D): orbital-alias evidence for sparse transit trains.

Given the times of m >= 2 transit-like events on one star: which periods put all of them at whole orbits, which
further transits would each period have placed inside the observed data, and what does the flux at those times
say about each period?

v2 (HOSTS-06, after the 2026-12-13 outside review; v1 wrongly disfavoured true periods 5-8% of the time):
1. Enumerate: with span D = t_m - t_1, candidate periods P = D / n (P >= P_MIN); the cycle numbers follow, and a
   period is kept when some (epoch, period) puts every event within its timing tolerance (TOL_DURATIONS x duration
   + TTV_DAYS). That is a linear feasibility problem: solved as a Chebyshev (min-max residual) fit, and the feasible
   period range [P_lo, P_hi] is kept. (v1 tested a least-squares fit against a max-residual rule and rejected
   feasible periods.)
2. Measure every predicted epoch inside the data (not an observed event): the box depth delta(g) for each timing
   offset g on a grid within the epoch's tolerance (the event tolerance plus the spread the feasible period range
   allows at that cycle), with noise sigma from same-width box means in the surrounding data, outside the searched
   window (red noise counts). No transit is ever injected into the flux being judged.
3. Evidence: Gaussian box model, delta ~ N(d, sigma) with a transit of depth d at offset g, N(0, sigma) without.
   For the alias against "no transits at its predicted epochs",
       B = integral over d of prior(d) x prod_j mean_g exp((delta_jg d - d^2/2) / sigma_j^2),
   with ONE depth d shared by every epoch (prior: the observed events' depth and its error, truncated at 0; exact
   quadrature, no Monte Carlo) and the timing averaged per epoch. Weak dips raise B (evidence for the alias);
   flat flux where a deep transit was due lowers it. An alias is "disfavoured" when B < 1/BF_DISFAVOUR (1/100):
   if the model is right, a true period falls below 1/k with probability at most 1/k (Markov's inequality on the
   likelihood ratio), so this is a 1% rule by construction, checked by the withheld-transit test.
4. Gaps: epochs without coverage contribute nothing.

Status until HOSTS-05's near-threshold gate passes: the scores are diagnostic; no public dossier may exclude a
period on them alone (DEC-29, review 2026-12-13). Disclosed limits: box transit shape; Gaussian box noise from
local box means; the depth prior comes from the observed events, which a search selected (biased deep near
threshold; HOSTS-05 must test search-selected events); TESS coverage not yet in.
"""
import math

import numpy as np

P_MIN = 30.0
TOL_DURATIONS = 0.25
TTV_DAYS = 0.1
MIN_COVERAGE = 0.5
BF_DISFAVOUR = 100.0
LOCAL_DURATIONS = 10
BIN_DAYS = 0.0204   # Kepler long cadence, the expected-points scale
N_DEPTH = 241


def _chebyshev(t, k):
    """(t0, P, max_resid) minimising the largest |t_i - t0 - k_i P|."""
    from scipy.optimize import linprog
    n = len(t)
    # variables t0, P, s ; minimise s ; +-(t_i - t0 - k_i P) <= s
    a = np.vstack([np.column_stack([-np.ones(n), -k, -np.ones(n)]), np.column_stack([np.ones(n), k, -np.ones(n)])])
    b = np.concatenate([-t, t])
    r = linprog([0, 0, 1], A_ub=a, b_ub=b, bounds=[(None, None), (None, None), (0, None)], method="highs")
    return (float(r.x[0]), float(r.x[1]), float(r.x[2])) if r.success else None


def _period_range(t, k, tol):
    """[P_lo, P_hi] over every (t0, P) with all |t_i - t0 - k_i P| <= tol."""
    from scipy.optimize import linprog
    n = len(t)
    a = np.vstack([np.column_stack([-np.ones(n), -k]), np.column_stack([np.ones(n), k])])
    b = np.concatenate([tol - t, tol + t])
    out = []
    for c in ([0, 1], [0, -1]):
        r = linprog(c, A_ub=a, b_ub=b, bounds=[(None, None), (None, None)], method="highs")
        if not r.success:
            return None
        out.append(float(r.x[1]))
    return out[0], out[1]


def enumerate_aliases(events, duration, p_min=P_MIN, tol=None):
    """events: observed mid-times (days). Returns [{period, epoch, cycles, max_resid, period_range}], longest first."""
    t = np.sort(np.asarray(events, float))
    if t.size < 2:
        raise ValueError("need at least two events")
    tol = TOL_DURATIONS * duration + TTV_DAYS if tol is None else tol
    span = t[-1] - t[0]
    out = []
    for n in range(1, int((span + tol) // p_min) + 1):
        k = np.round((t - t[0]) / (span / n))
        if len(set(k)) < t.size:
            continue
        fit = _chebyshev(t, k)
        if fit is None or fit[2] > tol + 1e-9:
            continue
        rng_ = _period_range(t, k, tol)
        if rng_ is None:
            continue
        t0, p, s = fit
        out.append({"period": p, "epoch": t0, "cycles": [int(x) for x in k], "max_resid": s,
                    "period_range": [rng_[0], rng_[1]]})
    return out


class Local:
    """The data around one centre, with its baseline and box-mean noise measured outside the searched window."""

    def __init__(self, t, f, centre, duration, tol):
        lo, hi = np.searchsorted(t, [centre - LOCAL_DURATIONS * duration - tol, centre + LOCAL_DURATIONS * duration + tol])
        self.t, self.f, self.c, self.d = t[lo:hi], f[lo:hi], centre, duration
        self.expected = duration / BIN_DAYS
        out = np.abs(self.t - centre) > duration + tol
        self.base = self.sig = None
        if out.sum() < 3 * MIN_COVERAGE * self.expected:
            return
        to, fo = self.t[out], self.f[out]
        self.base = float(np.median(fo))
        edges = np.arange(to.min(), to.max(), duration)
        idx = np.digitize(to, edges)
        means = [fo[idx == i].mean() for i in np.unique(idx) if (idx == i).sum() >= MIN_COVERAGE * self.expected]
        if len(means) >= 5:
            means = np.asarray(means)
            sig = 1.4826 * np.median(np.abs(means - np.median(means)))
            self.sig = float(sig) if sig > 0 else None

    def depth(self, centre, width=None):
        """Box depth at `centre` (None without coverage or noise estimate)."""
        w = self.d if width is None else width
        m = np.abs(self.t - centre) <= w / 2
        if self.sig is None or m.sum() < MIN_COVERAGE * w / BIN_DAYS:
            return None
        return self.base - float(self.f[m].mean())

    def snr(self, centre, width=None):
        d = self.depth(centre, width)
        return None if d is None else d / self.sig


def epoch_depths(t, f, centre, duration, tol):
    """(depths over the timing grid, sigma) at one predicted epoch, or (None, None) without data."""
    loc = Local(t, f, centre, duration, tol)
    if loc.sig is None:
        return None, None
    ds = [loc.depth(c) for c in np.arange(centre - tol, centre + tol + 1e-9, max(duration / 8, BIN_DAYS))]
    ds = [d for d in ds if d is not None]
    return (np.asarray(ds), loc.sig) if ds else (None, None)


def depth_prior(depth, depth_err, n=N_DEPTH):
    """Quadrature nodes and log-weights for d ~ N(depth, depth_err) truncated at d >= 0."""
    if not depth_err or depth_err <= 0:
        return np.array([max(depth, 0.0)]), np.array([0.0])
    lo, hi = max(0.0, depth - 6 * depth_err), max(depth + 6 * depth_err, 1e-12)
    d = np.linspace(lo, hi, n)
    lw = -0.5 * ((d - depth) / depth_err) ** 2
    lw -= np.log(np.sum(np.exp(lw - lw.max()))) + lw.max()
    return d, lw


def _logmeanexp(x, axis):
    m = np.max(x, axis=axis, keepdims=True)
    return np.squeeze(m, axis=axis) + np.log(np.mean(np.exp(x - m), axis=axis))


def log_bayes_factor(epochs, depth, depth_err):
    """epochs: [(depths over timing grid, sigma)]; ln B for 'transits of a shared depth' against 'none'."""
    if not epochs:
        return 0.0
    d, lw = depth_prior(depth, depth_err)
    total = lw.copy()
    for ds, sig in epochs:
        ll = (ds[None, :] * d[:, None] - 0.5 * d[:, None] ** 2) / sig ** 2     # (depth node, timing offset)
        total += _logmeanexp(ll, axis=1)
    m = total.max()
    return float(m + np.log(np.sum(np.exp(total - m))))


def measured_depth(t, f, events, duration, tol):
    """Inverse-variance mean box depth of the observed events and its error (events lacking coverage skipped)."""
    vals = []
    for c in events:
        loc = Local(t, f, c, duration, tol)
        dd = loc.depth(c)
        if dd is not None:
            vals.append((dd, loc.sig))
    if not vals:
        return None, None
    w = np.array([1 / s ** 2 for _, s in vals])
    d = np.array([x for x, _ in vals])
    return float(np.sum(w * d) / np.sum(w)), float(1 / math.sqrt(np.sum(w)))


def judge(t, f, events, duration, depth=None, depth_err=None, seed=0, p_min=P_MIN):
    """Every alias with its predicted epochs, per-epoch evidence and ln B; status 'disfavoured' below 1/100.
    depth/depth_err default to the observed events' measured box depth. `seed` is kept for API compatibility."""
    t, f = np.asarray(t, float), np.asarray(f, float)
    o = np.argsort(t)
    t, f = t[o], f[o]
    tol = TOL_DURATIONS * duration + TTV_DAYS
    if depth is None:
        depth, depth_err = measured_depth(t, f, events, duration, tol)
        if depth is None:
            raise ValueError("no observed event has coverage")
    res = []
    for a in enumerate_aliases(events, duration, p_min, tol):
        p, t0 = a["period"], a["epoch"]
        half_spread = 0.5 * (a["period_range"][1] - a["period_range"][0])
        kmid = 0.5 * (min(a["cycles"]) + max(a["cycles"]))
        ks = range(math.ceil((t.min() - t0) / p - 1e-9), math.floor((t.max() - t0) / p + 1e-9) + 1)
        preds, used = [], []
        for k in ks:
            if k in a["cycles"]:
                continue
            c = t0 + k * p
            tol_k = tol + half_spread * abs(k - kmid)
            ds, sig = epoch_depths(t, f, c, duration, tol_k)
            row = {"cycle": k, "epoch": c, "tolerance": tol_k}
            if ds is None:
                row.update(state="no data", ln_lr=None)
            else:
                lr = log_bayes_factor([(ds, sig)], depth, depth_err)
                row.update(state="for" if lr > 0 else "against", ln_lr=lr, expected_snr=depth / sig,
                           best_snr=float(ds.max() / sig))
                used.append((ds, sig))
            preds.append(row)
        lnb = log_bayes_factor(used, depth, depth_err)
        res.append({**a, "predicted": preds, "ln_bayes_factor": lnb,
                    "n_present": sum(r["state"] == "for" for r in preds),
                    "n_absent": sum(r["state"] == "against" for r in preds),
                    "n_no_data": sum(r["state"] == "no data" for r in preds),
                    "p_no_detections": math.exp(min(lnb, 0.0)),   # kept for v1 readers: min(B, 1)
                    "status": "disfavoured" if lnb < -math.log(BF_DISFAVOUR) else "surviving",
                    "diagnostic_only": True})
    return res


def next_transits(alias, after, n=3, sigma_event=None):
    """Next n epochs after `after`, with 1-sigma from the least-squares epoch-period covariance:
    var(T_k) = var(T0) + k^2 var(P) + 2k cov(T0, P), event timing sigma = tolerance / 2 by default."""
    k = np.asarray(alias["cycles"], float)
    t = alias["epoch"] + alias["period"] * k
    a = np.column_stack([np.ones_like(k), k])
    se = sigma_event if sigma_event is not None else 0.5 * (TOL_DURATIONS * alias.get("duration", 0.4) + TTV_DAYS)
    cov = se ** 2 * np.linalg.inv(a.T @ a) if len(k) > 1 else np.diag([se ** 2, se ** 2])
    p, t0 = alias["period"], alias["epoch"]
    k0 = math.ceil((after - t0) / p)
    out = []
    for kk in range(k0, k0 + n):
        var = cov[0, 0] + kk ** 2 * cov[1, 1] + 2 * kk * cov[0, 1]
        out.append({"cycle": kk, "epoch": t0 + kk * p, "sigma": float(math.sqrt(max(var, 0.0)))})
    return out


# --- validation ---------------------------------------------------------------------------------------------------
def withheld_trials(snr, n=1500, seed=125):
    """The 2026-12-13 reviewer's stress test: a 400 d planet with transits at 100, 500, 900 and 1,300 d in white
    noise; the first three are given as events, the fourth stays in the flux. Returns how often the true period
    is disfavoured (p_min = 300 isolates the true-period decision; depth error 20%)."""
    duration, dt, sigma = 0.4, 0.0204, 1e-4
    observed = [100.0, 500.0, 900.0]
    centres = np.array(observed + [1300.0])
    rng = np.random.default_rng(seed)
    depth = snr * sigma / math.sqrt(duration / dt)
    against = rejected = 0
    for i in range(n):
        t = np.arange(96.0, 1304.0, dt) + rng.uniform(0, dt)
        f = 1 + rng.normal(0, sigma, len(t))
        for c in centres:
            f[np.abs(t - c) <= duration / 2] -= depth
        a = next(a for a in judge(t, f, observed, duration, depth, depth / 5, seed=i, p_min=300)
                 if abs(a["period"] - 400) < 1e-6)
        against += a["n_absent"]
        rejected += a["status"] == "disfavoured"
    return {"snr": snr, "trials": n, "fourth_reads_against": against, "true_disfavoured": rejected,
            "fraction": rejected / n}


def _planted_one(args):
    """One recovered CAL-V injection: the search's transit windows with data become events, minus one withheld
    transit (kept in the flux); the planted period must survive and wrong aliases should fall."""
    import json
    from pathlib import Path
    from src.calv_mes import searched_curve
    from src.transit_consistency import passes
    path, seed = args
    rec = json.loads(Path(path).read_text())
    inj = rec["injection"]
    peak = next(pk for pk in rec["periodic"]["peaks"] if passes(pk)
                and abs(pk["period_days"] / inj["period_days"] - 1) <= 0.01)
    dur = float(peak["duration_days"])
    t, f = searched_curve(int(rec["archive_id"]), inj)
    o = np.argsort(t)
    t, f = t[o], f[o]
    tol = TOL_DURATIONS * dur + TTV_DAYS
    covered = [w["epoch"] for w in peak["windows"] if Local(t, f, w["epoch"], dur, tol).depth(w["epoch"]) is not None]
    rng = np.random.default_rng(seed)
    hold = int(rng.integers(len(covered))) if len(covered) >= 3 else None
    events = [e for i, e in enumerate(covered) if i != hold]
    res = judge(t, f, events, dur)
    truth = [a for a in res if abs(a["period"] / inj["period_days"] - 1) <= 0.01]
    return {"kic": int(rec["archive_id"]), "planted_period": inj["period_days"], "events": events,
            "withheld": None if hold is None else covered[hold], "duration": dur,
            "n_aliases": len(res), "true_alias_found": bool(truth),
            "true_alias_status": truth[0]["status"] if truth else None,
            "true_ln_bf": truth[0]["ln_bayes_factor"] if truth else None,
            "n_disfavoured": sum(a["status"] == "disfavoured" for a in res),
            "n_surviving": sum(a["status"] == "surviving" for a in res),
            "aliases": [{k: a[k] for k in ("period", "status", "ln_bayes_factor", "n_absent", "n_present",
                                           "n_no_data", "period_range")} for a in res]}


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
    s = {"check": "HOSTS-06 planted, one transit withheld", "n": len(rows),
         "true_period_survives": sum(r["true_alias_status"] == "surviving" for r in rows),
         "true_period_enumerated": sum(r["true_alias_found"] for r in rows),
         "planets_with_an_alias_ruled_out": sum(r["n_disfavoured"] > 0 for r in rows),
         "planets_with_unique_period": sum(r["n_surviving"] == 1 for r in rows), "rows": rows}
    Path(out).write_text(json.dumps(s, indent=1) + "\n")
    return s


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["planted", "withheld"])
    ap.add_argument("out")
    ap.add_argument("--calv-run", default="docs/reports/CAL-V/run")
    ap.add_argument("--n", type=int, default=12)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    if a.cmd == "planted":
        s = planted(a.calv_run, a.out, a.n, a.workers)
        print(json.dumps({k: v for k, v in s.items() if k != "rows"}, indent=1))
    else:
        rows = [withheld_trials(x, n=a.n) for x in (3.0, 4.0, 5.0)]
        Path(a.out).write_text(json.dumps({"check": "HOSTS-06 withheld fourth transit", "rows": rows}, indent=1) + "\n")
        print(json.dumps(rows, indent=1))
