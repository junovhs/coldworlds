from src.vetting_calv13 import merge_neighbours, resume_test

OFF = {"nbr": None, "edge": None, "late": None, "arc": None, "detrend": None, "dur": None}


def r(label, period, kic, dur=0.9, kind="reflect"):
    return {"label": label, "kind": kind, "kic": kic, "pass_number": 1, "n_good": 4, "period_days": period, "sde": 20.0,
            "n_events": 3, "year_phase_arc": 0.5, "min_edge_days": 5.0, "frac_within_1.5d": 0.0,
            "duration_ratio": dur, "side": "hold"}


def test_neighbour_detail_merges_by_star_pass_and_period():
    rows = [r("null", 450.123456, 7), r("known", 100.0, 8, kind="plain")]
    detail = [{"kind": "reflect", "kic": 7, "pass_number": 1, "period_days": 450.1234, "max_hit_fraction": 0.5}]
    merge_neighbours(rows, detail)
    assert rows[0]["nbr_max_hit_fraction"] == 0.5 and rows[1]["nbr_max_hit_fraction"] is None


def test_resume_test_needs_half_the_nulls_killed_and_at_most_a_tenth_of_injections():
    nulls = [r("null", 450.0, k, dur=0.28 if k < 5 else 0.9) for k in range(10)]
    injs = [r("inj_recovered", 60.0 if k < 5 else 450.0, 100 + k, kind="inject") for k in range(10)]
    th = {**OFF, "dur": 0.35}
    out = resume_test(nulls + injs, th)
    assert out["all"]["null"]["fraction"] == 0.5 and out["all"]["inj_recovered"]["killed"] == 0
    assert out["all"]["passes"] and out["300_700"]["inj_recovered"]["n"] == 5
    assert not resume_test(nulls + injs, OFF)["all"]["passes"]
