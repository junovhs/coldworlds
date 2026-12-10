import pytest
from src.vetting_archive_history import compare


def test_period_alone_does_not_match_tce():
    peak = {"period_days": 120, "windows": [
        {"epoch": t, "cadences": c} for t,c in [(320.,10),(440.,8),(560.,0)]
    ]}
    row = {"kepid": 52, "tce_period": 120, "tce_time0bk": 200, "tce_duration": 4}
    good = compare(52,peak,[row])
    assert good["ephemeris_matches"][0]["covered_phase_matches"]==2
    bad = compare(52,peak,[{**row,"tce_time0bk":210}])
    assert not bad["ephemeris_matches"] and bad["period_only_matches"]
    with pytest.raises(ValueError):
        compare(53,peak,[row])
