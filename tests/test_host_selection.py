"""500-host selection engine on synthetic rosters (HOSTS-12; no real roster is selected here)."""

import random

from src.host_selection import BLOCKS, canonical, select


def synthetic(n=1200, seed=7):
    rng = random.Random(seed)
    parent = rng.sample(range(1_000_000, 13_000_000), n)
    feats = {}
    for k in parent:
        feats[k] = {
            "multiplicity": rng.choice([1, 1, 1, 1, 2, 2, 3, 4, 5]),
            "cdpp_long_ppm": rng.lognormvariate(4.5, 0.6),
            "useful_quarters": rng.randint(8, 18),
            "tess_sensitivity": None if rng.random() < 0.1 else rng.random() * 20,
            "kepmag": 10 + rng.random() * 6,
        }
    excl = {"short_coverage": parent[:40], "benchmark": parent[30:38], "r1_development": parent[100:160]}
    return parent, excl, feats


def test_reproducible_blocks_and_rejections_kept():
    parent, excl, feats = synthetic()
    a = canonical(select(parent, excl, feats, "test-seed", describe_columns=["kepmag"]))
    b = canonical(select(list(reversed(parent)), excl, feats, "test-seed", describe_columns=["kepmag"]))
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


def test_random_arm_is_drawn_before_and_independent_of_scores():
    parent, excl, feats = synthetic()
    base = select(parent, excl, feats, "s")["random_arm"]
    flipped = {k: {**v, "cdpp_long_ppm": -v["cdpp_long_ppm"], "multiplicity": -v["multiplicity"]}
               for k, v in feats.items()}
    assert select(parent, excl, flipped, "s")["random_arm"] == base
    assert select(parent, excl, {}, "s")["random_arm"] == base


def test_ranking_missing_values_and_ties():
    parent = list(range(1, 701))
    feats = {k: {"multiplicity": 1, "cdpp_long_ppm": 100.0, "useful_quarters": 17,
                 "tess_sensitivity": 1.0} for k in parent}
    feats[650] = {"multiplicity": 9, "cdpp_long_ppm": 1.0, "useful_quarters": 18, "tess_sensitivity": 99.0}
    feats[651] = {"multiplicity": 9, "cdpp_long_ppm": 1.0, "useful_quarters": 18, "tess_sensitivity": None}
    res = select(parent, {}, feats, "tie")
    rows = {r["kic"]: r for r in res["ranked_arm"]}
    random_arm = set(res["random_arm"])
    if 650 not in random_arm:
        assert res["ranked_arm"][0]["kic"] == 650
    if 651 not in random_arm:
        assert rows[651]["missing"] == ["tess_sensitivity"] and rows[651]["percentiles"]["tess_sensitivity"] == 0.5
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
