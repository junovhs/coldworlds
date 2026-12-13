import pytest

import src.gate_b2 as g

TH_V1 = {"arc": None, "detrend": None, "dur": 0.4, "edge": 0.67, "late": 13.0, "nbr": None}


def _row(kind="reflect", kic=1, period=350.0, pass_number=1, label="null", window=None, n_good=4, sde=12.5,
         n_events=4, **kw):
    r = {"kind": kind, "kic": kic, "period_days": period, "pass_number": pass_number, "label": label,
         "n_good": n_good, "sde": sde, "n_events": n_events, "year_phase_arc": 0.5, "frac_within_1.5d": 0.0,
         "duration_ratio": 1.0, "min_edge_days": 5.0, **kw}
    if window:
        r["window"] = window
    return r


def test_routed_rows_take_short_below_the_cut_long_above_and_drop_cross_window_duplicates():
    short = [_row(period=120.0), _row(period=299.0), _row(period=450.0)]
    long_ = [_row(period=100.0), _row(period=301.0), _row(period=500.0)]
    out = g.routed_rows(short, long_)
    assert [(r["period_days"], r["window"]) for r in out] == [(120.0, "1.5"), (299.0, "1.5"), (500.0, "3.0")]
    # a different label at the same period is not a duplicate
    out = g.routed_rows([_row(period=299.0, label="null")], [_row(period=300.5, label="inj_recovered")])
    assert len(out) == 2


def test_noise_keeps_real_pass_numbers_so_the_late_veto_is_unchanged():
    # regression: a 3.0 d pass-1 row at 350 d with SDE < 13 must survive (late applies from pass 2 only)
    rows = g.flag_mirrored([_row(window="3.0", pass_number=1, n_good=3)], {})
    assert g.noise(rows, TH_V1, {}, {"reflect": 10, "scramble": 10})["low"] == 1
    rows = g.flag_mirrored([_row(window="3.0", pass_number=2, n_good=3)], {})
    assert g.noise(rows, TH_V1, {}, {"reflect": 10, "scramble": 10})["low"] == 0


def test_noise_counts_each_star_once_on_its_best_list_and_drops_mirrored_peaks():
    meas = {("reflect", 2, 1, "1.5"): {"n_events": 30, "depth_chi2r": 0.5}}
    rows = [_row(kic=1, window="3.0", n_good=3), _row(kic=1, window="1.5", period=200.0, pass_number=1),
            _row(kic=2, window="1.5", period=40.0, n_events=30, n_good=30),
            _row(kind="scramble", kic=2, window="1.5", period=40.0, n_events=30, n_good=30)]
    rows = g.flag_mirrored(rows, meas)
    out = g.noise(rows, TH_V1, meas, {"reflect": 10, "scramble": 10})
    fam = out["accounting"]["families"]
    assert fam["reflect"]["main_kics"] == [1] and fam["reflect"]["low_kics"] == []
    assert fam["reflect"]["mirrored_only_stars"] == 1
    assert fam["scramble"]["main_kics"] == [2]          # scrambled peaks are never mirrored
    assert (out["main"], out["low"]) == (2, 0)


def test_only_short_window_reflected_rows_with_ten_events_need_measuring():
    rows = [_row(window="1.5", n_events=10), _row(window="1.5", n_events=9), _row(window="3.0", n_events=12),
            _row(kind="scramble", window="1.5", n_events=20), _row(window="1.5", n_events=20, label="inj_recovered")]
    assert g.needs_measuring(rows) == [rows[0]]


def test_stage_hold_is_never_read():
    with pytest.raises(ValueError):
        g._load("docs/reports/CALV-W15/hold/inject/1.json")
    with pytest.raises(ValueError):
        g.build(w15_dirs=("docs/reports/CALV-W15/hold",))
