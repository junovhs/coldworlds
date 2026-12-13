"""R4 purity forecast (DEC-17; Claude Science: "expected false alarms <= 2x expected real").

For a grind scope of n_stars, the expected false alarms are the after-vetting null survival rate (main-list
null stars per null curve, measured on held-out or fresh nulls) times n_stars; the expected real new planets
are the per-star yield of new, detectable, vetted planets times n_stars. Both scale with n_stars, so R4 is a
statement about rates:

    pass  <=>  null_rate <= RATIO_MAX x real_per_star

The null rate is a measured binomial proportion, so it is reported with its exact (Clopper-Pearson) 95%
interval, and the forecast is judged twice: on the point estimate and on the upper bound. R4 counts as met
only on the upper bound (a lucky small sample must not pass it). The per-star real yield is an input with a
low and a high value, never a fit: it comes from the literature yield review (STRATEGY-01) or, later, from
occurrence x transit probability x measured completeness x not-yet-catalogued fraction.

Also reported: the break-even null rate, and how many fresh null curves with zero survivors would be needed to
show the rate is below it at 95% (about 3 / rate).
"""
import argparse
import json
import math

from scipy.stats import beta

RATIO_MAX = 2.0
CONF = 0.95


def clopper_pearson(k, n, conf=CONF):
    a = 1 - conf
    lo = 0.0 if k == 0 else float(beta.ppf(a / 2, k, n - k + 1))
    hi = 1.0 if k == n else float(beta.ppf(1 - a / 2, k + 1, n - k))
    return lo, hi


def upper_one_sided(k, n, conf=CONF):
    return 1.0 if k == n else float(beta.ppf(conf, k + 1, n - k))


def curves_needed(rate, conf=CONF):
    """Fresh null curves with zero survivors that put the one-sided upper bound at `rate`."""
    return math.ceil(math.log(1 - conf) / math.log(1 - rate))


def noise_only_forecast(n_stars, null_survivors, null_curves, real_per_star):
    """LEGACY (GATE-10). Noise-only planning view; gives NO R4 verdict. R4 is judged only by noise_budget and
    budget_verdicts (DEC-23 in full: surviving main-list yield and astrophysical term; DEC-30, GATE-21).
    real_per_star: (low, high) per-star yield of real new planets in this scope."""
    rate = null_survivors / null_curves
    lo, hi = clopper_pearson(null_survivors, null_curves)
    up = upper_one_sided(null_survivors, null_curves)
    r_lo, r_hi = real_per_star
    out = {"n_stars": n_stars, "null_survivors": null_survivors, "null_curves": null_curves,
           "null_rate": rate, "null_rate_95": [lo, hi], "null_rate_upper_95": up,
           "real_per_star": [r_lo, r_hi],
           "expected_false_alarms": [rate * n_stars, up * n_stars],
           "expected_real": [r_lo * n_stars, r_hi * n_stars],
           "ratio_max": RATIO_MAX}
    for name, r in (("low", r_lo), ("high", r_hi)):
        be = RATIO_MAX * r
        out[f"break_even_rate_{name}"] = be
        out[f"pass_point_{name}"] = rate <= be
        out[f"pass_upper_{name}"] = up <= be
        out[f"gap_point_{name}"] = rate / be if be else None
        out[f"curves_needed_at_zero_{name}"] = curves_needed(be) if 0 < be < 1 else None
    out["r4_verdict"] = "not assessed: noise-only view; use noise_budget/budget_verdicts (DEC-30)"
    return out


# --- GATE-19 / DEC-29 (2.1): DEC-23's full definition ---------------------------------------------------------
# expected real (surviving main list)  Y = new detectable planets x search completeness x vetting keep x main-list share
# expected astrophysical false         A = N x astrophysical false-positive rate x survival through the full chain
# expected noise false                 N x U (U = one-sided 95% upper limit of the per-host noise rate)
# purity = Y / (Y + A + N U) >= PURITY_MIN  <=>  U <= (Y (1/PURITY_MIN - 1) - A) / N   (= (2Y - A)/N at 1/3)

PURITY_MIN = 1 / 3


def surviving_yield(new_detectable, completeness, vetting_keep, main_share):
    return new_detectable * completeness * vetting_keep * main_share


def noise_budget(n_hosts, y_main, a_astro, purity_min=PURITY_MIN):
    """Largest per-host noise upper limit U that keeps main-list purity >= purity_min (<= 0: infeasible, C1)."""
    return (y_main * (1 / purity_min - 1) - a_astro) / n_hosts


def budget_verdicts(u, eligible_hosts, n_hosts, conf=CONF):
    """DEC-29 C1-C3 for an independent-host, zero-survivor design."""
    best = 1 - (1 - conf) ** (1 / n_hosts)          # U reachable with every host and 0 survivors
    need = curves_needed(u, conf) if 0 < u < 1 else None
    return {"U": u, "hosts_needed_at_zero": need, "best_possible_U_all_hosts": best,
            "C1_budget_nonpositive": u <= 0, "C2_too_few_eligible_hosts": need is None or need > eligible_hosts,
            "C3_below_all_host_bound": u < best}


def eligible_hosts(roster_json="shards/P1-HOSTS-targets.json", exclude=("docs/reports/CAL-V/known-targets.txt",
                                                                       "docs/reports/CAL-V/fp-targets.txt")):
    """Hosts in the frozen roster minus every development list given (GATE-21; GATE-20 adds more exclusions)."""
    from pathlib import Path
    hosts = set(json.loads(Path(roster_json).read_text())["host_ids"])
    out = {"roster": len(hosts)}
    left = set(hosts)
    for path in exclude:
        ids = set(map(int, Path(path).read_text().split()))
        out[path] = {"listed": len(ids), "in_roster": len(hosts & ids)}
        left -= ids
    out["eligible"] = len(left)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="R4 noise budget (DEC-23 in full; the only R4 verdict path, DEC-30)")
    ap.add_argument("--hosts", type=int, default=3521)
    ap.add_argument("--y-main", type=float, required=True, help="expected real planets surviving to the main list")
    ap.add_argument("--a-astro", type=float, required=True, help="expected surviving astrophysical false positives")
    ap.add_argument("--eligible", type=int, help="independent eligible hosts (default: roster minus R1 and FP lists)")
    a = ap.parse_args()
    elig = a.eligible if a.eligible is not None else eligible_hosts()["eligible"]
    u = noise_budget(a.hosts, a.y_main, a.a_astro)
    print(json.dumps({"eligible_hosts": elig, **budget_verdicts(u, elig, a.hosts)}, indent=1))
