import pytest

from src.purity_forecast import clopper_pearson, curves_needed, noise_only_forecast as forecast, upper_one_sided


def test_zero_in_three_thousand_gives_the_rule_of_three():
    assert upper_one_sided(0, 3000) == pytest.approx(3 / 3000, rel=0.01)
    assert curves_needed(1e-3) == pytest.approx(2995, abs=5)
    lo, hi = clopper_pearson(6, 265)
    assert lo < 6 / 265 < hi


def test_r4_is_judged_on_the_upper_bound_not_the_lucky_point():
    # 0 survivors in 300 curves: point rate 0 passes, but the upper bound (1%) is far above 2 x 1e-4
    f = forecast(65267, 0, 300, (1e-4, 2.5e-3))
    assert f["pass_point_low"] and not f["pass_upper_low"] and f["r4_verdict"].startswith("not assessed")
    # 0 in 20,000 against a 1e-3 yield: met
    assert forecast(10000, 0, 20000, (1e-3, 2e-3))["pass_upper_low"]


def test_current_held_out_rate_fails_for_random_kepler_dwarfs():
    f = forecast(65267, 6, 265, (1e-4, 1e-4))
    assert not f["pass_upper_low"] and "r4_met" not in f
    assert f["gap_point_low"] == pytest.approx((6 / 265) / 2e-4)
    assert f["expected_false_alarms"][0] == pytest.approx(65267 * 6 / 265)


def test_noise_budget_reproduces_science_table():
    from src.purity_forecast import budget_verdicts, curves_needed, noise_budget
    for y, a, u, n in ((2.0, 0.0, 1.136e-3, 2636), (2.0, 0.5, 9.94e-4, 3013), (2.0, 1.0, 8.52e-4, 3515),
                       (1.5, 0.5, 7.10e-4, 4218), (1.5, 1.0, 5.68e-4, 5273)):
        got = noise_budget(3521, y, a)
        assert abs(got - u) < 1e-6 and curves_needed(got) == n
    v = budget_verdicts(noise_budget(3521, 1.5, 1.0), eligible_hosts=3275, n_hosts=3521)
    assert v["C2_too_few_eligible_hosts"] and v["C3_below_all_host_bound"] and not v["C1_budget_nonpositive"]
    assert budget_verdicts(noise_budget(3521, 0.2, 1.0), 3521, 3521)["C1_budget_nonpositive"]


def test_surviving_yield_multiplies_the_losses():
    from src.purity_forecast import surviving_yield
    assert abs(surviving_yield(2.0, 0.9, 0.95, 0.9) - 1.539) < 1e-9


def test_eligible_hosts_come_from_the_roster_intersection():
    from src.purity_forecast import eligible_hosts
    e = eligible_hosts()
    assert e["roster"] == 3521 and e["docs/reports/CAL-V/known-targets.txt"]["in_roster"] == 235
    assert e["eligible"] == 3278     # review 2026-12-13: 3,286 minus the 8 FP-control hosts


def test_contamination_limit_at_all_hosts():
    # review 2026-12-13: with Y = 1.539 and every host clean, A may be at most 0.0835 (not "any A > 0")
    a_max = 2 * 1.539 - 3521 * (1 - 0.05 ** (1 / 3521))
    assert abs(a_max - 0.08354) < 1e-4
