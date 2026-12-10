import json
from pathlib import Path

import pytest

from src.scramble_pilot_targets import build, eligible_prefix, select


def test_excludes_any_catalogue_match_and_never_skips_higher_rank():
    groups = {
        "base": set(range(1, 9)), "tuning_a": {3}, "tuning_b": {4},
        "calibration": {1}, "confirmation": {2}, "koi": {5}, "eb": {6},
    }
    ids, _ = eligible_prefix(groups)
    assert set(ids) == {7, 8}
    assert select(ids, {ids[0]: list(range(7)), ids[1]: list(range(8))}, 1)[0]["kic"] == ids[1]
    with pytest.raises(ValueError, match="uninterrupted prefix"):
        select(ids, {ids[1]: list(range(8))}, 1)


def test_frozen_pilot_rebuilds_from_archived_metadata():
    root = Path(__file__).resolve().parents[1]
    data = json.loads((root / "shards/P1-CAL-scramble-pilot-metadata.json").read_text())
    replay = build(root, observed_at=data["observed_at"], coverage=dict(data["coverage_prefix"]))
    assert replay == data
    assert replay["launch_ready"] is False
    assert len(replay["selected_archive_metadata"]) == 32
