import gzip
import hashlib
import json
from pathlib import Path

from src.vetting_size import SIZE_CEILING_RJUP, STELLAR, for_peak, load_stellar, size

SUN = {"radius": 1.0, "radius_err2": -0.1, "mass": 1.0, "logg": 4.44, "teff": 5772}


def test_jupiter_around_sun_passes_and_stellar_companion_is_vetoed():
    jup = size(365.25, 0.54, 0.0101, SUN)                   # Jupiter-size, Earth orbit: 13 h central transit
    assert 0.9 < jup["rp_rjup"] < 1.1 and jup["size_veto"] is False
    assert 0.9 < jup["dur_ratio"] < 1.1
    m_dwarf = size(66.0, 0.5, 0.06, SUN)                    # 6% deep: 0.24 R_sun companion
    assert m_dwarf["rp_rjup_lo"] > SIZE_CEILING_RJUP and m_dwarf["size_veto"] is True


def test_ceiling_uses_the_lower_one_sigma_radius():
    star = {**SUN, "radius": 2.5, "radius_err2": -0.8}
    r = size(80.0, 0.6, 0.0075, star)                       # k = 0.087: 2.2 R_J at R*, 1.5 R_J at R* - 1 sigma
    assert r["rp_rjup"] > SIZE_CEILING_RJUP and r["size_veto"] is False


def test_missing_star_or_depth_never_vetoes():
    assert size(50.0, 0.3, 0.01, None)["size_veto"] is None
    assert size(50.0, 0.3, None, SUN)["size_veto"] is None
    peak = {"period_days": 50.0, "duration_days": 0.3, "depth": 0.99}
    assert for_peak(123, peak, {})["size_veto"] is None
    assert for_peak(123, peak, {123: SUN})["rp_rjup"] > 0.9


def test_rule_engine_size_veto_is_physical_and_off_unless_switched_on():
    from src.vetting_rule import METRICS, decide
    off = {m: None for m in METRICS}
    row = {"period_days": 66.0, "pass_number": 1, "n_good": 20, "sde": 40.0, "n_events": 20, "year_phase_arc": 1.0,
           "size_veto": True}
    assert "size" not in METRICS                            # not one of the 5 tuned thresholds
    assert decide(row, off) == "main"                       # frozen rules without the key are unchanged
    assert decide(row, {**off, "size": True}) == "veto"
    assert decide({**row, "size_veto": None}, {**off, "size": True}) == "main"


def test_frozen_stellar_table_matches_its_manifest():
    man = json.loads(Path(STELLAR).with_name("dr25-stellar.manifest.json").read_text())
    assert hashlib.sha256(Path(STELLAR).read_bytes()).hexdigest() == man["file_sha256"]
    with gzip.open(STELLAR, "rt") as fh:
        assert sum(1 for _ in fh) - 1 == man["n_rows"]
    assert load_stellar()[8845026]["radius"] > 0             # K00044's host is in the table
