import pytest

from src import host_tess_intervals as hti

CSV = """Sector,Orbit,Start of Orbit,End of Orbit
14,35,2019-07-18 20:30:00,2019-07-31 21:30:00
14,36,2019-08-01 20:15:00,2019-08-14 17:05:00
56,119,2022-09-01 00:00:00,2022-09-07 00:00:00
56,119,2022-09-07 12:00:00,2022-09-14 00:00:00
# Created by test
"""


def test_conversion_matches_btjd_plus_2167():
    # 2019-07-18 20:30:00 UTC = JD 2458683.354167 UTC; + 69.184 s -> BTJD 1683.354968
    assert hti.utc_to_bkjd("2019-07-18 20:30:00") == pytest.approx(1683.354968 + 2167, abs=1e-5)


def test_orbits_keep_downlink_gaps_and_half_orbits():
    o = hti.read_orbits(CSV)
    assert len(o[14]) == 2 and o[14][0][1] < o[14][1][0]
    assert len(o[56]) == 2


def test_unknown_stays_unknown_and_missing_sector_is_an_error():
    o = hti.read_orbits(CSV)
    assert hti.host_intervals(None, o) is None
    assert hti.host_intervals([], o) == []
    with pytest.raises(KeyError):
        hti.host_intervals([{"sector": 99}], o)


def test_overlap_is_refused():
    bad = "Sector,Orbit,Start of Orbit,End of Orbit\n1,1,2019-01-01 00:00:00,2019-01-10 00:00:00\n" \
          "1,2,2019-01-09 00:00:00,2019-01-20 00:00:00\n"
    with pytest.raises(ValueError):
        hti.read_orbits(bad)


def test_build_sums_orbit_days():
    t = hti.build(CSV, {"rows": [{"kic": 1, "sectors": [{"sector": 14}]}, {"kic": 2, "sectors": None}]})
    assert t["counts"]["unknown"] == 1
    assert 25.0 < t["rows"][0]["orbit_days"] < 27.0
