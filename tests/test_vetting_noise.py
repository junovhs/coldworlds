import numpy as np

from src.vetting_noise import adopt, derive, flags, measure, recurs, threshold_at_loss

P, E, D = 50.0, 10.0, 0.4


def _curve(depths, seed=1):
    rng = np.random.default_rng(seed)
    t = np.arange(0.0, 1500.0, 1 / 48)
    f = 1.0 + rng.normal(0, 2e-4, t.size)
    for k, d in enumerate(depths):
        c = E + k * P
        f[np.abs(t - c) <= D / 2] -= d
    return t, f


def test_real_periodic_transit_looks_consistent():
    t, f = _curve([5e-4] * 30)
    m = measure(t, f, P, E, D)
    assert m["n_events"] == 30
    assert m["single_share"] < 0.4
    assert m["drop_frac"] > 0.9
    assert m["depth_chi2r"] < 2.5


def test_one_dominant_dip_is_flagged_by_share_and_drop():
    depths = [0.0] * 30
    depths[7] = 6e-3
    t, f = _curve(depths)
    m = measure(t, f, P, E, D)
    assert m["single_share"] > 0.8
    assert m["drop_frac"] < 0.4
    assert m["depth_chi2r"] > 10


def test_recurrence_reads_other_passes():
    rec = {"periodic": {"peaks": [{"iteration": 0, "period_days": 30.08}, {"iteration": 1, "period_days": 30.10},
                                  {"iteration": 2, "period_days": 400.0}]}}
    assert recurs(rec, rec["periodic"]["peaks"][0]) == 1
    assert recurs(rec, rec["periodic"]["peaks"][2]) == 0


def test_threshold_at_fixed_planted_loss():
    vals = [i / 100 for i in range(100)]          # 0.00 .. 0.99
    th = threshold_at_loss(vals, "hi", 0.01)       # may flag 1 of 100
    assert sum(v >= th for v in vals) == 1
    th = threshold_at_loss(vals, "lo", 0.01)
    assert sum(v <= th for v in vals) == 1
    assert sum(v >= threshold_at_loss(vals[:50], "hi", 0.01) for v in vals[:50]) == 0   # 1% of 50 -> 0 allowed


def test_flags_respect_direction():
    th = {"single_share": 0.8, "drop_frac": 0.3, "depth_chi2r": None, "recur": 1}
    assert flags({"single_share": 0.9, "drop_frac": 0.5, "recur": 0}, th) == ["single_share"]
    assert flags({"single_share": 0.1, "drop_frac": 0.2, "recur": 1}, th) == ["drop_frac", "recur"]


def test_adoption_rule_keeps_only_checks_that_clear_half_the_band_at_fixed_loss():
    inj = [{"label": "inj_recovered", "kind": "inject", "kic": i, "period_days": 100.0, "single_share": 0.3,
            "drop_frac": 0.9, "depth_chi2r": 1.0, "recur": 0} for i in range(100)]
    nul = [{"label": "null", "kind": "reflect", "kic": 1000 + i, "period_days": 60.0, "single_share": 0.95,
            "drop_frac": 0.9, "depth_chi2r": 1.0, "recur": int(i == 0)} for i in range(4)]
    res = adopt(inj + nul)
    assert res["single_share"]["kept"] and res["single_share"]["band_null_stars_removed"] == 4
    assert res["single_share"]["planted_loss"] <= 0.01
    assert not res["drop_frac"]["kept"]
    assert not res["recur"]["kept"] and res["recur"]["band_null_stars_removed"] == 1


def test_normalised_share_is_one_for_equal_events_whatever_their_number():
    for n in (3, 10, 40):
        d = derive({"n_events": n, "single_share": 1 / n ** 0.5, "drop_frac": ((n - 1) / n) ** 0.5})
        assert abs(d["share_norm"] - 1) < 1e-9 and abs(d["drop_norm"] - 1) < 1e-9
