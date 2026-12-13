"""HOSTS-22: the HOSTS-05 evaluation harness is deterministic, keeps its splits apart, guards the evaluation
split and scores a lost true period as a loss."""
import numpy as np
import pytest

from src import alias_eval as ae


def test_systems_are_deterministic_and_splits_never_share_seeds():
    a, b = ae.make_system("dev", 3), ae.make_system("dev", 3)
    assert a["period"] == b["period"] and a["events"] == b["events"]
    assert np.array_equal(a["f"], b["f"])
    dev = {ae.seed_for("dev", i) for i in range(2000)}
    ev = {ae.seed_for("eval", i) for i in range(2000)}
    assert not dev & ev


def test_events_are_measured_from_flux_not_planted_times():
    s = ae.make_system("dev", 0)
    sel = [m for m in s["measured"] if m["state"] == "selected"]
    assert sel and all(m["snr"] >= ae.SELECT_SNR for m in sel)
    assert any(m["time"] != m["planted"] for m in sel)
    assert len(s["events"]) == len(sel)


def test_eval_split_is_guarded(tmp_path):
    with pytest.raises(SystemExit):
        ae.run("eval", 1, tmp_path / "peek.json", workers=1)


def test_scoring_counts_a_disfavoured_true_period_as_lost():
    al = [{"period": 400.0, "status": "disfavoured", "n_absent": 1, "n_present": 0},
          {"period": 200.0, "status": "surviving", "n_absent": 0, "n_present": 1}]
    s = ae._score(al, 401.0)
    assert s["true_lost"] and s["true_lost_at"] == "evidence" and s["unique_incorrect"]
    s = ae._score(al[1:], 401.0)
    assert s["true_lost_at"] == "enumeration"
    al[0]["status"] = "surviving"
    s = ae._score(al, 401.0)
    assert not s["true_lost"] and s["unresolved"] and s["n_wrong_testable"] == 1
