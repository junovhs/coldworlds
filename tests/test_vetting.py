import pytest

from src.vetting import screen_kepler


def peak(period):
    return {"period_days": period, "sde": 24, "vetting": {"snr_per_transit": [5, 5, 5]}}


def test_real_koi_rows_separate_confirmed_planet_and_binary_alias():
    confirmed = {"kepid": 4813563, "kepoi_name": "K01959.01", "kepler_name": "Kepler-1026 b",
                 "koi_disposition": "CONFIRMED", "koi_period": 36.5157639, "koi_fpflag_ss": 0}
    binary = {"kepid": 10274244, "kepoi_name": "K07303.01", "kepler_name": None,
              "koi_disposition": "FALSE POSITIVE", "koi_period": 13.68369259, "koi_fpflag_ss": 1}
    a = screen_kepler(4813563, peak(36.52), [confirmed])
    b = screen_kepler(10274244, peak(41.10), [binary])
    assert a["outcome"] == "catalogued_signal"
    assert a["matches"][0]["kepler_name"] == "Kepler-1026 b"
    assert (b["outcome"], b["stage"], b["matches"][0]["period_ratio"]) == (
        "known_false_positive", "KOI_crossmatch", 3)
    assert screen_kepler(4813563, peak(109.55), [confirmed])["outcome"] == "unvetted"


def test_spacecraft_bands_are_screened_but_unmatched_is_not_vetted():
    assert screen_kepler(3097891, peak(372.0), [])["outcome"] == "spacecraft_period_veto"
    assert screen_kepler(3097891, peak(186.2), [])["outcome"] == "spacecraft_period_veto"
    assert screen_kepler(12734905, peak(325.4), [])["outcome"] == "unvetted"
    with pytest.raises(ValueError, match="another target"):
        screen_kepler(12734905, peak(325.4), [{"kepid": 3097891}])


def test_tls_diagnostics_do_not_turn_missing_data_into_even_or_odd_events():
    from src.vetting import tls_diagnostics

    p = {"duration_days": 0.2,
         "windows": [{"epoch": 100, "cadences": 8}, {"epoch": 150, "cadences": 0},
                     {"epoch": 200, "cadences": 9}],
         "vetting": {"transit_depths": [0.998, None, 0.999], "snr_per_transit": [4, 0, 2],
                     "odd_even_mismatch": 1.1}}
    d = tls_diagnostics(p)
    assert [(e["window"], e["depth_ppm"]) for e in d["events"]] == [(1, 2000), (3, 1000)]
    assert d["empty_or_unmeasured_windows"] == 1
    p["vetting"]["snr_per_transit"].pop()
    with pytest.raises(ValueError, match="aligned"):
        tls_diagnostics(p)


def test_post_mask_period_recurrence_is_one_percent_and_forward_only():
    from src.vetting import post_mask_matches

    first = {"iteration": 1, "period_days": 40.0}
    rows = [{"iteration": 2, "period_days": 40.4},
            {"iteration": 0, "period_days": 40.0},
            {"iteration": 3, "period_days": 39.5999},
            {"iteration": 4, "period_days": 80.0}]
    assert [r["iteration"] for r in post_mask_matches(first, rows)] == [2]
