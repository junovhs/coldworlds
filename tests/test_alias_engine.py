import numpy as np

from src.alias_engine import enumerate_aliases, judge, next_transits

DUR = 0.4


def _curve(period, t0, depth, gaps=(), seed=0, span=(0.0, 1470.0), sigma=1e-4):
    rng = np.random.default_rng(seed)
    t = np.arange(span[0], span[1], 0.0204)
    for a, b in gaps:
        t = t[(t < a) | (t > b)]
    f = 1 + rng.normal(0, sigma, t.size)
    ph = (t - t0 + 0.5 * period) % period - 0.5 * period
    f[np.abs(ph) <= DUR / 2] -= depth
    return t, f


def test_enumeration_keeps_all_integer_divisions_and_rejects_inconsistent_trains():
    al = enumerate_aliases([100.0, 500.0, 900.0], DUR)
    assert [round(a["period"]) for a in al[:3]] == [400, 200, 133]
    assert all(a["cycles"][1] * 2 == a["cycles"][2] for a in al)
    # a third event 30 d off: no long period fits; a short one (30.74 d, cycles 0/13/27) genuinely does, within
    # the 0.2 d tolerance (v1's least-squares test missed it, the same bug as the 400 d counterexample)
    odd = enumerate_aliases([100.0, 500.0, 930.0], DUR)
    assert all(a["period"] < 100 and a["max_resid"] <= 0.2 for a in odd)


def test_true_period_survives_and_sub_harmonics_are_ruled_out_by_missing_transits():
    # 400 d planet, 3 transits in the data; P/2 = 200 d predicts transits at 300 and 700 d where data exist
    t, f = _curve(400.0, 100.0, 1e-3)
    res = {round(a["period"]): a for a in judge(t, f, [100.0, 500.0, 900.0], DUR, 1e-3, 1e-4)}
    assert res[400]["status"] == "surviving" and res[400]["n_absent"] == 0
    assert res[200]["status"] == "disfavoured" and res[200]["ln_bayes_factor"] < -20


def test_a_gap_at_the_predicted_epochs_keeps_the_alias_alive():
    t, f = _curve(400.0, 100.0, 1e-3, gaps=((295, 305), (695, 705), (1095, 1105)))
    res = {round(a["period"]): a for a in judge(t, f, [100.0, 500.0, 900.0], DUR, 1e-3, 1e-4)}
    assert res[200]["status"] == "surviving" and res[200]["n_no_data"] == 3


def test_a_weak_signal_cannot_rule_out_its_aliases():
    # depth comparable to the noise of one box: a missing predicted transit is weak evidence
    t, f = _curve(400.0, 100.0, 2e-5, sigma=1e-4)
    res = {round(a["period"]): a for a in judge(t, f, [100.0, 500.0, 900.0], DUR, 2e-5, 1e-5)}
    assert res[200]["status"] == "surviving"




def test_a_feasible_period_is_not_lost_to_a_least_squares_fit():
    # review 2026-12-13: P = 400, epoch 100.175 puts every event within 0.175 d (tolerance 0.2 d); v1 returned []
    al = enumerate_aliases([100.0, 500.35, 900.0], DUR)
    assert al and abs(al[0]["period"] - 400.0) < 1e-6 and al[0]["max_resid"] <= 0.2
    lo, hi = al[0]["period_range"]
    assert lo < 400.0 < hi


def test_a_weak_real_transit_counts_for_the_period_not_against_it():
    # a fourth transit at the true period, too weak to "detect", must not knock the true period out
    from src.alias_engine import withheld_trials
    r = withheld_trials(4.0, n=150, seed=7)
    assert r["true_disfavoured"] <= 1          # v1: about 8% at SNR 4


def test_one_depth_is_shared_by_all_predicted_epochs():
    # review 2026-12-13 example: with an uncertain shared depth, four flat epochs are weaker evidence than
    # multiplying per-epoch evidence would claim
    from src.alias_engine import log_bayes_factor
    flat = [(np.zeros(1), 1.0)] * 4
    joint = log_bayes_factor(flat, depth=2.0, depth_err=1.5)
    per_epoch = 4 * log_bayes_factor(flat[:1], depth=2.0, depth_err=1.5)
    assert joint > per_epoch


def test_prediction_windows_come_from_the_fit_covariance():
    a = {"period": 400.0, "epoch": 100.0, "cycles": [0, 1, 2], "duration": 0.4}
    nx = next_transits(a, after=1500.0)
    assert [round(x["epoch"]) for x in nx] == [1700, 2100, 2500]
    assert nx[0]["sigma"] < nx[1]["sigma"] < nx[2]["sigma"]
