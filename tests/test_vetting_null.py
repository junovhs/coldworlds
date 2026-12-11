import json

import pytest

from src.vetting import KEPLER_NULL_TRANSFORMS, KEPLER_PHASE_YEAR_DAYS, KEPLER_PHASE_ZERO_BKJD
from src.vetting import kepler_year_diagnostic, run_kepler_screen_records
from src.vetting_pipeline import screen_disposition


def test_year_phase_uses_shortest_circular_arc_and_ignores_empty_windows():
    def window(phase, cycle, cadences=12):
        return {"epoch": KEPLER_PHASE_ZERO_BKJD + (phase + cycle) * KEPLER_PHASE_YEAR_DAYS,
                "cadences": cadences}
    peak = {"windows": [window(.97, 0), window(.05, 1), window(.13, 2), window(.6, 3, 0)]}
    d = kepler_year_diagnostic(peak)
    assert d["observed_windows"] == 3
    assert d["shortest_phase_arc"] == pytest.approx(.16)
    assert d["flagged"] and not d["veto"]
    peak["windows"][-1]["cadences"] = 12
    assert kepler_year_diagnostic(peak)["flagged"] is False


def test_transformed_kepler_requires_opt_in_and_flag_does_not_change_outcome():
    peak = {"period_days": 395., "epoch": 10., "iteration": 0, "duration_days": .5,
            "sde": 17., "windows": [{"epoch": 10. + i*395., "cadences": 12} for i in range(3)],
            "vetting": {"snr_per_transit": [5, 5, 5], "transit_depths": [.999]*3,
                        "odd_even_mismatch": None}}
    target = {"archive_id": 1234, "transform": KEPLER_NULL_TRANSFORMS[0],
              "periodic": {"peaks": [peak]}}
    record = json.dumps(target).encode()
    with pytest.raises(ValueError, match="only Kepler"):
        run_kepler_screen_records([record], catalogue_rows=[])
    result, = run_kepler_screen_records([record], transformed_kepler=True, catalogue_rows=[])["screens"]
    assert result["kepler_year_diagnostic"]["flagged"]
    assert result["outcome"] == "unvetted"
    assert screen_disposition(result)["stage3"] == "pending"
