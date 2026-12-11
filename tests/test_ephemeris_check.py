from src.ephemeris_check import TARGET_BKJD, compare, fit, timing_sigma


def peak(period, epoch, snrs, duration=0.4, depth=0.001):
    return {"period_days": period, "epoch": epoch, "duration_days": duration, "depth": 1 - depth,
            "vetting": {"snr_per_transit": snrs}}


def lit(period, t0, sp, st):
    return {"t0": t0, "period": period, "var_t0": st * st, "var_p": sp * sp, "cov": 0.0}


def test_timing_sigma_shrinks_with_snr():
    assert timing_sigma(0.4, 0.001, 20) < timing_sigma(0.4, 0.001, 10) / 1.9


def test_matching_ephemeris_agrees_and_a_5_sigma_period_error_does_not():
    ours = fit(peak(120.0, 150.0, [10.0, 0.0, 10.0, 10.0, 10.0, 10.0]))
    assert ours["var_p"] > 0 and ours["var_t0"] > 0
    same = compare(ours, lit(120.0, 150.0, 1e-4, 1e-3))
    assert same["agree"] and abs(same["t_ours"] - TARGET_BKJD) <= 60
    # Shift the literature period so the 2027 prediction is 5 combined sigma away.
    n = round((TARGET_BKJD - 150.0) / 120.0)
    off = 5 * same["sigma_ours"] * 1.05 / n
    assert not compare(ours, lit(120.0 + off, 150.0, 1e-6, 1e-4))["agree"]


def test_a_double_period_alias_still_compares_against_the_nearest_literature_transit():
    ours = fit(peak(240.0, 150.0, [12.0, 12.0, 12.0]))
    assert compare(ours, lit(120.0, 150.0, 1e-4, 1e-3))["agree"]
