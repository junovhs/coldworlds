import math

from src.routed_window import argmax_window, bootstrap, dedupe, gate_a, routed


def test_routing_takes_short_below_the_cut_and_long_above():
    assert routed([40.0, 350.0], [41.0, 360.0, 200.0]) == [40.0, 360.0]
    assert routed([40.0], None) is None
    # limits: cut +inf is the plain short search, cut 0 is the plain long search
    assert routed([40.0, 350.0], [360.0], math.inf) == [40.0, 350.0]
    assert routed([40.0, 350.0], [360.0], 0.0) == [360.0]


def test_duplicates_within_one_percent_count_once():
    assert dedupe([100.0, 100.5, 300.0]) == [100.0, 300.0]


def test_ties_go_to_the_longer_window():
    c = {"0.5": 1, "0.75": 2, "1.0": 5, "1.5": 5, "3.0": 4}
    assert argmax_window(c) == "1.5"


def _row(period, windows_at_10):
    return {"period": period, "by_window": {w: {"mes": 12.0 if w in windows_at_10 else 5.0}
                                            for w in ("0.5", "0.75", "1.0", "1.5", "3.0")}}


def test_bootstrap_is_seeded_and_picks_the_clear_winner():
    rows = [_row(50, {"1.5"}) for _ in range(20)] + [_row(400, {"3.0", "1.5"}) for _ in range(5)]
    b = bootstrap(rows, n=200)
    assert b == bootstrap(rows, n=200)
    assert b["w15_share"] == 1.0 and b["rt_share"] == 1.0   # long leg ties 1.5 and 3.0: goes to 3.0


def test_gate_a_rules():
    boot = {"rt_share": 0.9, "w15_share": 0.5}
    assert gate_a(258, 259, 1.2, 1.58, boot)["chosen"] == "RT"            # A1
    g = gate_a(258, 259, 1.4, 1.58, boot)
    assert g["chosen"] == "RT" and g["rule"] == "A2"                       # lower ratio among R1 >= 250
    assert gate_a(249, 259, 1.1, 1.58, boot)["chosen"] == "W15"
    assert gate_a(249, 248, 1.1, 1.58, boot)["chosen"] is None
    assert gate_a(249, 259, 1.1, 1.58, boot)["selection_dependent"] is True  # 0.5 < 0.8
