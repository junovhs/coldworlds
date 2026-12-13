import hashlib
import json
import pytest

import src.gate_c as gc

TH_RT = {"arc": None, "cent": None, "detrend": None, "dio": None, "dur": 0.35, "edge": 0.67, "late": 18.0,
         "nbr": None, "sec": None, "vshape": None}
TH_V1 = {"arc": None, "cent": None, "detrend": None, "dio": None, "dur": 0.4, "edge": 0.67, "late": 13.0,
         "nbr": None, "sec": None, "vshape": None}


def _row(kind="reflect", kic=1, period=350.0, pass_number=1, label="null", window="3.0", n_good=4, sde=20.0,
         n_events=4, side="hold", **kw):
    return {"kind": kind, "kic": kic, "period_days": period, "pass_number": pass_number, "label": label,
            "window": window, "n_good": n_good, "sde": sde, "n_events": n_events, "side": side,
            "year_phase_arc": 0.5, "frac_within_1.5d": 0.0, "duration_ratio": 1.0, "min_edge_days": 5.0, **kw}


def _write_rules(tmp_path):
    r_rt = tmp_path / "rt.json"
    r_v1 = tmp_path / "v1.json"
    r_rt.write_text(json.dumps({"thresholds": TH_RT}))
    r_v1.write_text(json.dumps({"thresholds": TH_V1}))
    sha = hashlib.sha256(r_rt.read_bytes()).hexdigest()
    return r_rt, r_v1, sha


def _base_doc(rt, v1, problems=()):
    return {
        "side": "hold", "rt": rt, "v1": v1,
        "null_curves": {"reflect": 500, "scramble": 500},
        "accounting": {"inject": {"jobs": 20, "ok_both": 20, "skipped_both": 0}},
        "planted_by_band": {"<300": 15, "300-730": 5, ">730": 0},
        "w15_null_gap_diag": {}, "problems": list(problems),
    }


def test_gate_c_enforces_all_five_criteria_and_exact_5pct_known_loss(tmp_path):
    r_rt, r_v1, sha = _write_rules(tmp_path)
    # 15 short-period planted recovered by RT only + 5 long-period recovered by both
    rt = ([_row(kind="inject", kic=i, period=100.0, label="inj_recovered", window="1.5", planted_period_days=100.0)
           for i in range(1, 16)]
          + [_row(kind="inject", kic=100 + i, period=450.0, label="inj_recovered", window="3.0", planted_period_days=450.0)
             for i in range(1, 6)]
          # 19 confirmed planets surviving + 1 vetoed => 1/20 = 5.0% exact (PASS)
          + [_row(kind="plain", kic=200 + i, period=80.0, label="known", window="1.5") for i in range(1, 20)]
          + [_row(kind="plain", kic=220, period=80.0, label="known", window="1.5", duration_ratio=0.2)])
    v1 = [_row(kind="inject", kic=100 + i, period=450.0, label="inj_recovered", window="3.0", planted_period_days=450.0)
          for i in range(1, 6)]
    out = tmp_path / "pass.json"
    res = gc.score_hold(_base_doc(rt, v1), {}, r_rt, r_v1, out, expected_rule_sha=sha)
    assert res["verdict"] == "PASS"
    assert all(res["checks"].values())
    # One-shot guard refuses to overwrite
    with pytest.raises(FileExistsError):
        gc.score_hold(_base_doc(rt, v1), {}, r_rt, r_v1, out, expected_rule_sha=sha)

    # 1/19 = 5.26% > 5.0% exact => FAIL on known_loss
    rt_fail = [r for r in rt if not (r["label"] == "known" and r["kic"] == 201)]
    res2 = gc.score_hold(_base_doc(rt_fail, v1), {}, r_rt, r_v1, tmp_path / "fail_kn.json", expected_rule_sha=sha)
    assert res2["verdict"] == "FAIL"
    assert res2["checks"]["known_loss"] is False


def test_gate_c_long_period_guardrail_catches_300_730_regression(tmp_path):
    r_rt, r_v1, sha = _write_rules(tmp_path)
    # RT gains +18 short-period planets, but loses 3 in 300-730 d (bar >= v1 - 2) => FAIL
    rt = ([_row(kind="inject", kic=i, period=100.0, label="inj_recovered", window="1.5", planted_period_days=100.0)
           for i in range(1, 19)]
          + [_row(kind="inject", kic=101, period=450.0, label="inj_recovered", window="3.0", planted_period_days=450.0)]
          + [_row(kind="plain", kic=201, period=80.0, label="known", window="1.5")])
    v1 = [_row(kind="inject", kic=100 + i, period=450.0, label="inj_recovered", window="3.0", planted_period_days=450.0)
          for i in range(1, 5)]
    res = gc.score_hold(_base_doc(rt, v1), {}, r_rt, r_v1, tmp_path / "fail_long.json", expected_rule_sha=sha)
    assert res["checks"]["planted_main"] is True      # 19 >= 4 + 15
    assert res["checks"]["planted_long"] is False     # 1 < 4 - 2
    assert res["verdict"] == "FAIL"


def test_gate_c_invalid_on_accounting_problems_and_refuses_tune_rows(tmp_path):
    r_rt, r_v1, sha = _write_rules(tmp_path)
    rt = ([_row(kind="inject", kic=i, period=100.0, label="inj_recovered", window="1.5", planted_period_days=100.0)
           for i in range(1, 16)]
          + [_row(kind="plain", kic=201, period=80.0, label="known", window="1.5")])
    res = gc.score_hold(_base_doc(rt, [], problems=["inject 999: different planet"]), {}, r_rt, r_v1,
                        tmp_path / "inv.json", expected_rule_sha=sha)
    assert res["verdict"] == "INVALID"

    bad_side = [_row(side="tune")]
    with pytest.raises(ValueError):
        gc.score_hold(_base_doc(bad_side, []), {}, r_rt, r_v1, tmp_path / "tune.json", expected_rule_sha=sha)


def test_needs_measuring_hold_covers_both_windows_and_mirrored_raw_disclosure(tmp_path):
    r_rt, r_v1, sha = _write_rules(tmp_path)
    rows = [_row(window="1.5", period=60.0, kic=10, n_events=12, n_good=12),
            _row(window="3.0", period=450.0, kic=11, n_events=10, n_good=10),
            _row(window="1.5", period=60.0, kic=12, n_events=9, n_good=9)]
    need = gc.needs_measuring_hold(rows)
    assert [r["kic"] for r in need] == [10, 11]

    # Without measurements for kic 10 & 11, score_hold refuses
    with pytest.raises(ValueError, match="unmeasured mirrored-eligible"):
        gc.score_hold(_base_doc(rows, []), {}, r_rt, r_v1, tmp_path / "no_meas.json", expected_rule_sha=sha)

    meas = {("reflect", 10, 1, "1.5"): {"n_events": 12, "depth_chi2r": 0.5},
            ("reflect", 11, 1, "3.0"): {"n_events": 10, "depth_chi2r": 0.8}}
    rt = rows + [_row(kind="inject", kic=i, period=100.0, label="inj_recovered", window="1.5", planted_period_days=100.0)
                 for i in range(1, 16)] + [_row(kind="plain", kic=201, period=80.0, label="known", window="1.5")]
    res = gc.score_hold(_base_doc(rt, []), meas, r_rt, r_v1, tmp_path / "mir.json", expected_rule_sha=sha)
    assert res["rt_retuned"]["main"] == 1                        # kic 12 only
    assert res["raw_noise_without_mirrored_removal"]["main"] == 3  # kic 10, 11, 12
    assert len(res["mirrored_reclassifications"]) == 2
