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


def forecast(n_stars, null_survivors, null_curves, real_per_star):
    """real_per_star: (low, high) per-star yield of real new planets in this scope."""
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
    out["r4_met"] = bool(out["pass_upper_low"])   # judged on the upper bound and the low yield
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


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stars", type=int, required=True)
    ap.add_argument("--survivors", type=int, required=True)
    ap.add_argument("--curves", type=int, required=True)
    ap.add_argument("--real-low", type=float, required=True)
    ap.add_argument("--real-high", type=float, required=True)
    a = ap.parse_args()
    print(json.dumps(forecast(a.stars, a.survivors, a.curves, (a.real_low, a.real_high)), indent=1))
