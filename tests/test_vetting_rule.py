import json

import pytest

from src.vetting_rule import decide, evaluate_holdout, freeze, stats, tune


def row(label, period, side="tune", kic=1, kind="reflect", sde=20.0, pass_number=1, nbr=0.0, edge=0.0,
        min_edge=5.0, arc=0.5, n_events=4, n_good=4):
    return {"label": label, "period_days": period, "side": side, "kic": kic, "kind": kind, "sde": sde,
            "pass_number": pass_number, "nbr_max_hit_fraction": nbr, "frac_within_1.5d": edge,
            "min_edge_days": min_edge, "year_phase_arc": arc, "n_events": n_events,
            "n_good": n_good}


OFF = {"nbr": None, "edge": None, "late": None, "arc": None, "detrend": None}


def test_kepler_year_zone_is_never_phase_vetoed_and_needs_extra_evidence():
    th = {**OFF, "arc": 0.2}
    assert decide(row("null", 372.0, arc=0.01), th) == "main"           # zone: arc can't veto
    assert decide(row("null", 500.0, arc=0.01), th) == "veto"           # outside: it can
    assert decide(row("null", 372.0, min_edge=0.8), th) == "low"         # event near an edge: low list
    assert decide({**row("null", 372.0), "nbr_max_hit_fraction": None}, th) == "low"  # neighbours unchecked
    assert decide(row("null", 200.0, nbr=None, min_edge=0.1), th) == "main"           # zone rule only in zone


def test_late_pass_sde_only_bites_on_later_passes_in_300_700_d():
    th = {**OFF, "late": 15.0}
    assert decide(row("null", 400.0, sde=13.0, pass_number=2), th) == "veto"
    assert decide(row("null", 400.0, sde=13.0, pass_number=1), th) == "main"
    assert decide(row("null", 200.0, sde=13.0, pass_number=3), th) == "main"


def test_tuner_respects_injection_budget_and_never_sees_held_out_rows():
    # nulls sit near edges; one injection in 10 does too, so a strict edge cut costs 10% of injections
    nulls = [row("null", 450.0, kic=k, edge=1.0, min_edge=0.5) for k in range(10)]
    injs = [row("inj_recovered", 450.0, kic=100 + k, kind="inject", edge=1.0 if k == 0 else 0.0)
            for k in range(10)]
    t = tune(nulls + injs, null_curves=100)
    assert t["tune_stats"]["inj_loss"] <= 0.05
    assert t["thresholds"]["edge"] is None             # the edge cut would cost 10%: refused
    t = tune(nulls + injs, null_curves=100, max_inj_loss=0.10)
    assert t["thresholds"]["edge"] is not None and t["tune_stats"]["null_main_stars"] == 0
    with pytest.raises(ValueError):
        tune(nulls + [row("null", 450.0, side="hold")], null_curves=100)


def test_survivors_are_counted_per_star():
    rows = [row("null", 450.0, kic=7), row("null", 600.0, kic=7), row("null", 50.0, kic=8)]
    s = stats(rows, OFF, null_curves=10)
    assert (s["null_main_stars"], s["null_main_stars_300_700"], s["null_main_rate"]) == (2, 1, 0.2)


def test_freeze_never_overwrites_and_held_out_is_evaluated_once(tmp_path):
    tune_rows = [row("null", 450.0, kic=k) for k in range(3)]
    t = tune(tune_rows, null_curves=30)
    rule = tmp_path / "rule.json"
    freeze(t, tune_rows, rule)
    with pytest.raises(FileExistsError):
        freeze(t, tune_rows, rule)
    hold = [row("null", 450.0, side="hold", kic=9), row("fp", 100.0, side="hold", kind="plain")]
    rec = tmp_path / "holdout.json"
    doc = evaluate_holdout(rule, hold, 30, rec)
    assert doc["stats"]["null_main_stars"] == 1 and json.loads(rec.read_text())["frozen_rule_sha256"]
    with pytest.raises(FileExistsError):
        evaluate_holdout(rule, hold, 30, rec)
    with pytest.raises(ValueError):
        evaluate_holdout(rule, tune_rows, 30, tmp_path / "other.json")


def test_short_duration_vetoes_and_tuner_caps_active_metrics_and_guards_known_planets():
    th = {**OFF, "dur": 0.35}
    assert decide({**row("null", 450.0), "duration_ratio": 0.28}, th) == "veto"
    assert decide({**row("null", 450.0), "duration_ratio": 0.6}, th) == "main"
    assert decide(row("null", 450.0), th) == "main"                     # unmeasured never vetoes
    # nulls are short; one confirmed planet in 4 is too, so the duration cut would cost 25% of known planets
    nulls = [{**row("null", 450.0, kic=k), "duration_ratio": 0.28} for k in range(8)]
    known = [{**row("known", 100.0, kic=50 + k, kind="plain"), "duration_ratio": 0.3 if k == 0 else 0.9}
             for k in range(4)]
    t = tune(nulls + known, null_curves=50, grid={"nbr": [None], "edge": [None], "late": [None],
                                                   "arc": [None], "detrend": [None], "dur": [None, 0.35]})
    assert t["thresholds"]["dur"] is None and t["tune_stats"]["known_loss"] == 0
    big = {m: [None, 1.0] for m in ("nbr", "edge", "late", "arc", "detrend", "dur")}
    t = tune(nulls, null_curves=50, grid=big)
    assert sum(v is not None for v in t["thresholds"].values()) <= 5


def test_dec25_main_list_needs_four_good_transits_at_any_period():
    th = dict(OFF)
    assert decide(row("null", 450.0, n_events=3, n_good=3), th) == "low"
    assert decide(row("null", 60.0, n_events=12, n_good=3), th) == "low"     # no period cut
    assert decide(row("null", 450.0, n_events=4, n_good=4), th) == "main"
    assert decide(row("null", 450.0, edge=1.0, n_good=3), {**OFF, "edge": 0.5}) == "veto"  # vetoes come first
    with pytest.raises(KeyError):
        decide({k: v for k, v in row("null", 450.0).items() if k != "n_good"}, th)
