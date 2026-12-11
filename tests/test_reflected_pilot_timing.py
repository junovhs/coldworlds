import json

import pytest

from src.reflected_noise_score import SETTINGS, TRANSFORM, VERSIONS
from src.reflected_pilot_timing import audit


def test_timing_requires_exact_copies_even_if_minutes_unchanged(tmp_path):
    pilot, full = tmp_path / "pilot32", tmp_path / "full256"
    pilot.mkdir()
    full.mkdir()
    for name in ("pilot32-targets.txt", "full256-targets.txt"):
        (tmp_path / name).write_text("123\n")
    (pilot / "DONE").write_text("done\n")
    (pilot / "123.log").touch()
    row = dict(archive_id=123, transform=TRANSFORM, search="full", runtime_s=194.2,
               periodic=dict(settings=SETTINGS | {"iterations": 6}, versions=VERSIONS,
                             peaks=[dict(iteration=0, sde=9, epoch=1, period_days=400,
                                         vetting={"snr_per_transit": [5, 4, 3]})]))
    receipt = json.dumps(row)
    for folder in (pilot, full):
        (folder / "123.json").write_text(receipt)
    result = audit(tmp_path, expected=1)
    assert result["median_worker_seconds"] == 194.2
    assert result["by_pass_count"][0]["passes"] == 1
    assert result["identical_full_run_copies"] == 1
    (full / "123.json").write_text(receipt + "\n")
    with pytest.raises(ValueError, match="preserve"):
        audit(tmp_path, expected=1)
