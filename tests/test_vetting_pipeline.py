"""Verify catalogue routing on the frozen CAL inputs with snapshotted KOI rows."""
import json
from pathlib import Path

import pytest

from src import vetting
from src.vetting_cal import verified_inputs
from src.vetting_pipeline import build_cards, screen_disposition

REPORTS = Path(__file__).resolve().parents[1] / "docs/reports"


def test_full_cards_keep_known_planet_and_stop_koi_7303(monkeypatch):
    cal = REPORTS / "P1-CAL"
    pool = json.loads((cal / "vetting-pool.json").read_bytes())
    seal = json.loads((cal / "sealed.json").read_bytes())
    records, _ = verified_inputs(pool, seal, (cal / "receipts.jsonl.gz").read_bytes())
    archive = json.loads((REPORTS / "P1-CAL-vetting/initial-screen.json").read_bytes())
    monkeypatch.setattr(vetting, "tap", lambda _: archive["catalogue_rows"])
    audit = vetting.run_kepler_screen_records(records)
    audit["star_count"] = 32
    reference = json.loads((REPORTS / "PIPE-02/fixed-ephemeris.json").read_bytes())["known_control"]
    ready = [12734905, 3117123, 8331644]
    cards = {r["kic"]: r for r in build_cards(audit, reference, ready, 10274244)}
    assert len(cards) == 32
    known, = [p for p in cards[4813563]["peaks"] if p["outcome"] == "known_control_pass"]
    assert known["gaia_dr4_rows"][0]["source_id"] == "2103502465633672320"
    rejected, = [p for p in cards[10274244]["peaks"] if p["iteration"] == 0 and p["stage"] == "KOI_crossmatch"
                 and any(r["period_ratio"] == 3 for r in p["matches"])]
    assert rejected["outcome"] == "known_false_positive"
    assert rejected["tls_diagnostics"] is None
    for kic in ready:
        assert cards[kic]["inputs"] == ["P1-CAL", "READY-01"]
        assert any(p["stage3"] == "pending" for p in cards[kic]["peaks"])
    assert not any(p["stage3_pass"] for c in cards.values() for p in c["peaks"])


def test_catalogue_control_fails_closed_without_gaia():
    result = {"outcome": "catalogued_signal", "matches": [
        {"kepoi_name": "K01959.01", "koi_disposition": "CONFIRMED"}]}
    with pytest.raises(ValueError, match="Gaia DR4"):
        screen_disposition(result, {"koi": "K01959.01", "gaia_dr4_rows": []})


def test_recurrence_flags_only_unvetted_peaks_with_mask_provenance(monkeypatch):
    params = {"period_days": 40., "epoch": 100., "sde": 18., "duration_days": .3,
              "windows": [{"epoch": 100.+i*40., "cadences": 10} for i in range(3)],
              "vetting": {"snr_per_transit": [5, 6, 5], "transit_depths": [.999]*3,
                          "odd_even_mismatch": None}}
    target = {"archive_id": 1, "mission": "Kepler", "periodic": {
        "settings": {"mask_width": "2x duration"},
        "peaks": [{**params, "iteration": 0}, {**params, "iteration": 1, "period_days": 40.2}]}}
    monkeypatch.setattr(vetting, "tap", lambda _: [])
    result = vetting.run_kepler_screen_records([json.dumps(target).encode()])["screens"]
    assert all(p["variability_flag"]["matched_pass_pairs"][0]["later_iteration"] == 1 for p in result)
    assert all(screen_disposition(p)["stage3"] == "pending" for p in result)
    target["periodic"].pop("settings")
    result = vetting.run_kepler_screen_records([json.dumps(target).encode()])["screens"]
    assert all("variability_flag" not in p for p in result)
