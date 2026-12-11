import json

import pytest

from src.novelty import index, load, match, normalise

KOI = normalise("koi", {"kepid": 5, "kepoi_name": "K00001.01", "koi_disposition": "CONFIRMED",
                        "koi_period": 100.0, "koi_time0bk": 150.0, "koi_duration": 6.0})
SINGLE = normalise("single", {"kepid": 6, "name": "FM16 single", "t0": 700.0, "duration_hours": 12.0})
IDX = index([KOI, SINGLE])


def test_known_planet_and_its_double_period_alias_are_known_unrelated_epochs_are_new():
    assert match(5, [150.1, 250.0, 349.9], IDX)["status"] == "known"
    assert match(5, [150.0, 350.0, 550.0], IDX)["status"] == "known"         # P = 200 d alias
    assert match(5, [150.0, 210.0, 270.0, 330.0], IDX)["status"] == "partial"  # one event in four
    assert match(5, [190.0, 290.0, 390.0], IDX)["status"] == "new"
    assert match(7, [150.0, 250.0, 350.0], IDX)["status"] == "new"           # other star: never matched


def test_single_transit_entry_matches_by_epoch_only():
    assert match(6, [700.2, 1100.0], IDX)["status"] == "known"
    assert match(6, [701.0, 1100.0], IDX)["status"] == "new"


def test_frozen_catalogue_refuses_edited_rows(tmp_path):
    import hashlib
    rows = [KOI]
    p = tmp_path / "c.json"
    p.write_text(json.dumps({"rows": rows, "rows_sha256": hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()}))
    assert 5 in load(p)
    d = json.loads(p.read_text()); d["rows"][0]["t0"] = 151.0; p.write_text(json.dumps(d))
    with pytest.raises(ValueError):
        load(p)
