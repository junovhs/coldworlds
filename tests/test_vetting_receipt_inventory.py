import json
from pathlib import Path

import pytest

from src.vetting_receipt_inventory import CAL, CARDS, depth_pair, inventory

ROOT = Path(__file__).resolve().parents[1]


def test_inventory_reads_the_sealed_search_not_card_depth_fields(tmp_path):
    (tmp_path / CAL.parent).mkdir(parents=True)
    (tmp_path / CAL).symlink_to(ROOT / CAL, target_is_directory=True)
    (tmp_path / CARDS).mkdir(parents=True)
    for path in (ROOT / CARDS).glob("[0-9]*.json"):
        (tmp_path / CARDS / path.name).symlink_to(path)
    result = inventory(tmp_path)
    assert (result["peaks_checked"], result["unflagged_unresolved_peaks"]) == (75, 9)
    assert result["raw_tls_odd_even_depths"] == result["raw_tls_duration_and_radius_ratio"] == 9
    long = [p for p in result["peaks"] if p["period_days"] >= 300]
    assert len(long) == 7
    assert sum(min(p["data_windows_by_epoch_parity"]) == 1 for p in long) == 4
    row = result["peaks"][0]
    path = tmp_path / CARDS / f"{row['kic']}.json"
    card = json.loads(path.read_bytes())
    target = next(p for p in card["peaks"] if p["iteration"] == row["iteration"])
    target["input_sha256"] = "0" * 64
    path.unlink()
    path.write_text(json.dumps(card))
    with pytest.raises(ValueError, match="does not match the sealed pool"):
        inventory(tmp_path)


def test_missing_or_invalid_depth_error_is_not_a_measurement():
    for invalid in (None, [], [0.99, 0], [0.99, True], [0.99, float("nan")]):
        assert not depth_pair(invalid)
    assert depth_pair([0.99, 0.001])


def test_alternating_coverage_keeps_calendar_parity_across_gaps():
    from src.vetting_receipt_inventory import alternating_coverage

    peak = {"period_days": 300., "epoch": 900., "windows": [
        {"epoch": 300., "cadences": 18},
        {"epoch": 900., "cadences": 25},
        {"epoch": 1200., "cadences": 0},
        {"epoch": 1500., "cadences": 30},
    ]}
    assert alternating_coverage(peak) == [3, 0]
    peak["windows"][2]["epoch"] = 1201.
    with pytest.raises(ValueError, match="off-ephemeris"):
        alternating_coverage(peak)
