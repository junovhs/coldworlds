import pytest

from src.null_accounting import account, is_mirrored, upper95
from src.vetting_rule import stats

OFF = {"nbr": None, "edge": None, "late": None, "arc": None, "detrend": None}


def _row(kind, kic, period, n_good, pass_number=1):
    return {"label": "null", "kind": kind, "kic": kic, "side": "tune", "pass_number": pass_number,
            "period_days": period, "sde": 20.0, "nbr_max_hit_fraction": 0.0, "frac_within_1.5d": 0.0,
            "min_edge_days": 5.0, "year_phase_arc": 0.5, "n_events": n_good, "n_good": n_good}


def test_coherent_reflected_brightening_is_mirrored_and_short_noise_peak_is_kept():
    coherent = {"n_events": 33, "depth_chi2r": 0.94}
    assert is_mirrored(_row("reflect", 1, 43.0, 30), coherent)
    assert not is_mirrored(_row("reflect", 2, 250.0, 4), {"n_events": 4, "depth_chi2r": 0.5})    # < 10 events
    assert not is_mirrored(_row("reflect", 3, 43.0, 30), {"n_events": 30, "depth_chi2r": 3.0})   # incoherent
    assert not is_mirrored(_row("scramble", 4, 43.0, 30), coherent)                              # never scrambled
    assert not is_mirrored(_row("reflect", 5, 43.0, 30), None)                                   # unmeasured


def test_account_counts_stars_removes_mirrored_and_pools_families():
    rows = [_row("reflect", 1, 43.0, 30), _row("reflect", 1, 43.0, 29, pass_number=2),
            _row("reflect", 2, 250.0, 4), _row("reflect", 3, 500.0, 3),
            _row("scramble", 9, 296.0, 5), _row("scramble", 9, 600.0, 3, pass_number=2)]
    meas = {("reflect", 1, 1): {"n_events": 33, "depth_chi2r": 0.9}, ("reflect", 1, 2): {"n_events": 31, "depth_chi2r": 1.1},
            ("reflect", 2, 1): {"n_events": 4, "depth_chi2r": 0.5}}
    s = account(rows, OFF, meas, {"reflect": 500, "scramble": 500})
    r, c = s["families"]["reflect"], s["families"]["scramble"]
    assert (r["noise_main_stars"], r["noise_low_stars"], r["mirrored_only_stars"]) == (1, 1, 1)
    assert r["main_kics"] == [2] and r["unmeasured_peaks"] == 1
    assert (c["noise_main_stars"], c["noise_low_stars"]) == (1, 0)     # star 9 counts once, on its best list
    assert s["adopted"]["basis"] == "pooled" and s["adopted"]["main_stars"] == 2
    assert s["adopted"]["upper95"] == pytest.approx(upper95(2, 1000))


def test_families_that_differ_use_the_higher_rate():
    rows = [_row("scramble", k, 296.0, 5) for k in range(12)]
    s = account(rows, OFF, {}, {"reflect": 500, "scramble": 500})
    assert s["fisher_p"] < 0.05 and s["adopted"]["main_stars"] == 12 and s["adopted"]["curves"] == 500


def test_rule_stats_skip_rows_marked_mirrored():
    rows = [{**_row("reflect", 1, 43.0, 30), "mirrored_astrophysics": True}, _row("reflect", 2, 250.0, 4)]
    st = stats(rows, OFF, null_curves=100)
    assert st["null_main_stars"] == 1 and st["null_mirrored_peaks"] == 1


def test_upper95_matches_known_values():
    assert upper95(0, 2996) == pytest.approx(1.0e-3, rel=0.01)
    assert upper95(2, 1060) == pytest.approx(5.93e-3, rel=0.01)
