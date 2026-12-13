"""500-host selection engine on synthetic rosters (HOSTS-12; no real roster is selected here)."""

import random

import numpy as np

from src.host_selection import (BLOCKS, KEPLER_CADENCE_D, canonical, kepler_window, period_grid,
                                select, tess_followup)


def synthetic(n=1200, seed=7):
    rng = random.Random(seed)
    parent = rng.sample(range(1_000_000, 13_000_000), n)
    feats = {}
    for k in parent:
        feats[k] = {
            "multiplicity": rng.choice([1, 1, 1, 1, 2, 2, 3, 4, 5]),
            "cdpp_long_ppm": rng.lognormvariate(4.5, 0.6),
            "kepler_window3": rng.random(),
            "tess_followup": None if rng.random() < 0.1 else rng.random(),
            "kepmag": 10 + rng.random() * 6,
        }
    excl = {"short_coverage": parent[:40], "benchmark": parent[30:38], "r1_development": parent[100:160]}
    return parent, excl, feats


def test_reproducible_blocks_and_rejections_kept():
    parent, excl, feats = synthetic()
    a = canonical(select(parent, excl, feats, "test-seed"))
    b = canonical(select(list(reversed(parent)), excl, feats, "test-seed"))
    assert a == b  # byte-identical, independent of input order
    res = select(parent, excl, feats, "test-seed")
    assert res["counts"]["rejected"] == 100 and res["counts"]["eligible"] == 1100
    assert res["rejections"][str(parent[33])] == ["benchmark", "short_coverage"]
    assert [(blk["ranked"], blk["random"]) for blk in res["blocks"]] == BLOCKS
    dealt = [r["kic"] for blk in res["blocks"] for r in blk["order"]]
    assert len(dealt) == len(set(dealt)) == 500
    assert set(res["random_arm"]).isdisjoint(r["kic"] for r in res["ranked_arm"])
    assert not set(dealt) & {int(k) for k in res["rejections"]}
    assert canonical(select(parent, excl, feats, "other-seed")) != a
    assert res["audit"]["describe"]["ranked"]["numeric"]["kepmag"]["n"] == 400  # audit always runs


def test_random_arm_is_drawn_before_and_independent_of_scores():
    parent, excl, feats = synthetic()
    base = select(parent, excl, feats, "s")["random_arm"]
    flipped = {k: {**v, "cdpp_long_ppm": -v["cdpp_long_ppm"], "multiplicity": -v["multiplicity"]}
               for k, v in feats.items()}
    assert select(parent, excl, flipped, "s")["random_arm"] == base
    assert select(parent, excl, {}, "s")["random_arm"] == base


def test_ranking_missing_values_and_ties():
    parent = list(range(1, 701))
    feats = {k: {"multiplicity": 1, "cdpp_long_ppm": 100.0, "kepler_window3": 0.5,
                 "tess_followup": 0.1} for k in parent}
    feats[650] = {"multiplicity": 9, "cdpp_long_ppm": 1.0, "kepler_window3": 0.9, "tess_followup": 0.9}
    feats[651] = {"multiplicity": 9, "cdpp_long_ppm": 1.0, "kepler_window3": 0.9, "tess_followup": None}
    res = select(parent, {}, feats, "tie")
    rows = {r["kic"]: r for r in res["ranked_arm"]}
    random_arm = set(res["random_arm"])
    if 650 not in random_arm:
        assert res["ranked_arm"][0]["kic"] == 650
    if 651 not in random_arm:
        assert rows[651]["missing"] == ["tess_followup"] and rows[651]["percentiles"]["tess_followup"] == 0.5
    # the identical stars all tie; the hash tie rule, not KIC order, decides who gets in
    tied = [r["kic"] for r in res["ranked_arm"] if r["kic"] < 650]
    assert tied != sorted(tied)


def test_shortfall_keeps_ratio_and_reports_it():
    parent, excl, feats = synthetic(n=430)
    res = select(parent, excl, feats, "short")
    c = res["counts"]
    assert c["eligible"] == 330 and c["shortfall"] == 170
    assert c["random"] == 66 and c["ranked"] == 264
    assert sum(b["ranked"] + b["random"] for b in res["blocks"]) == 330


def test_window_matches_analytic_three_transit_probability_on_continuous_coverage():
    base = 1470.0
    times = np.arange(0.0, base, KEPLER_CADENCE_D)
    score, bands, K, periods, t0s = kepler_window(times)
    analytic = np.clip(base / periods - 2, 0, 1)
    assert np.abs(K.mean(axis=1) - analytic).max() < 0.02
    assert bands["300-450"] == 1.0 and bands["600-730"] < 0.3
    # a repeating annual gap costs window that a quarter count can't see
    gappy = times[(times % 372.5) > 93]
    assert kepler_window(gappy)[0] < score - 0.1


def test_tess_followup_zero_unknown_and_conditional():
    times = np.arange(0.0, 1470.0, KEPLER_CADENCE_D)
    _, _, K, periods, t0s = kepler_window(times)
    assert tess_followup(K, periods, t0s, None) is None          # unknown coverage stays missing
    assert tess_followup(K, periods, t0s, []) == 0.0              # verified absence is a physical zero
    one = tess_followup(K, periods, t0s, [(3600.0, 3627.4, 20.0)])
    assert 0.02 < one < 0.15                                       # one sector: a few per cent of phases
    assert tess_followup(K, periods, t0s, [(3600.0, 3627.4, 3.0)]) == 0.0  # too faint to see the event
    many = [(3600.0 + 60 * i, 3627.4 + 60 * i, 20.0) for i in range(10)]
    assert tess_followup(K, periods, t0s, many) > 3 * one


def test_concentration_sees_a_category_that_fills_the_whole_ranked_arm():
    rng = random.Random(3)
    parent = list(range(1, 3001))
    feats = {k: {"multiplicity": 3 if k <= 1000 else 1, "cdpp_long_ppm": rng.random(),
                 "kepler_window3": rng.random(), "tess_followup": rng.random()} for k in parent}
    res = select(parent, {}, feats, "conc", components={
        "multiplicity": {"direction": +1, "weight": 0.9, "cap": 3},
        "cdpp_long_ppm": {"direction": -1, "weight": 0.1}})
    c = res["audit"]["concentration"]["multiplicity"]
    assert c["max"] == 1.0 and c["seeded"] < 0.6 and c["level"] == "strong objection"
    assert res["audit"]["enrichment"]["multiplicity"]["3"]["ranked"] == 400
    loo = res["audit"]["leave_one_out"]["multiplicity"]
    assert loo["flag"] and loo["replaced"] > 0.4


def test_missingness_triggers_flag_without_changing_the_roster():
    parent, excl, feats = synthetic()
    for k in list(feats)[::10]:
        feats[k]["cdpp_long_ppm"] = None
    res = select(parent, excl, feats, "miss")
    trig = res["audit"]["missingness"]["review_triggers"]
    assert any(t.startswith("cdpp_long_ppm: eligible") for t in trig)
    assert len(res["ranked_arm"]) == 400
