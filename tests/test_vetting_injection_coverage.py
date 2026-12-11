import json
from pathlib import Path

import pytest

from src.vetting_injection_coverage import audit


def test_planted_coverage_replays_real_sealed_controls_and_rejects_bad_truth(tmp_path):
    root = Path(__file__).resolve().parents[1] / "docs/reports/P1-CAL"
    for name in ("sealed.json", "receipts.jsonl.gz", "verification.json"):
        (tmp_path / name).symlink_to(root / name)
    result = audit(tmp_path)
    assert result["planted_records_checked"] == 34
    assert result["periodic_matches_with_eight_quarters"] == 26
    assert result["long_period_matches"] == 5
    assert result["long_period_one_window_on_either_parity"] == 3
    p = tmp_path / "verification.json"
    data = json.loads(p.read_bytes())
    data["injections"][0]["truth"]["radius_earth"] += 1
    p.unlink()
    p.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="does not match the sealed results"):
        audit(tmp_path)
