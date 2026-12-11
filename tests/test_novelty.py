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


def test_eb_primary_and_half_phase_secondary_match_and_bjd0_converts_to_bkjd():
    from src.novelty import parse_eb_tsv
    tsv = "#comment\nKIC\tPer\tBJD0\n--------\t----\t----\n00000009\t  10.0000000\t54933.000000\n00000010\t\t54933.0\n"
    ebs = parse_eb_tsv(tsv)
    assert [e["kepid"] for e in ebs] == [9, 10]
    rows = [n for r in ebs for s in ("eb", "eb2") if (n := normalise(s, r))]
    assert len(rows) == 2                                     # the period-less EB is skipped
    idx = index(rows)
    assert match(9, [100.0, 110.0, 120.0, 130.0, 140.0], idx)["status"] == "known"          # BKJD 100 = BJD0 54933
    assert match(9, [105.0, 115.0, 125.0, 135.0, 145.0], idx)["status"] == "known"          # secondary at half phase
    assert match(9, [102.5, 112.5, 122.5, 132.5, 142.5], idx)["status"] == "new"


def test_short_period_entry_cannot_claim_every_epoch():
    ultra = normalise("eb", {"kepid": 11, "period": 0.3, "bjd0": 54933.0})
    idx = index([ultra])
    # 0.3 d binary: tolerance capped at P/4 = 0.075 d, so epochs mid-way between eclipses stay unmatched
    assert match(11, [100.15, 400.15, 700.15], idx)["status"] == "new"


def test_chance_coincidences_with_a_short_period_entry_are_only_partial():
    short = normalise("tce", {"kepid": 12, "tce_plnt_num": 1, "tce_period": 0.661876, "tce_time0bk": 131.881,
                              "tce_duration": 2.0})
    idx = index([short])
    p = 0.661876
    epochs = [131.881 + 700 * p, 131.881 + 1400 * p + 0.05, 131.881 + 2100 * p - 0.05, 131.881 + 2100 * p + 0.3]
    m = match(12, epochs, idx)
    assert m["matched_events"] == 3 and m["status"] == "partial"     # 3 of 4 at 50% phase coverage: chance
    long = normalise("koi", {"kepid": 13, "kepoi_name": "K9.01", "koi_disposition": "CONFIRMED",
                             "koi_period": 3.6563, "koi_time0bk": 132.518, "koi_duration": 3.0})
    alias = [132.518 + 9 * 3.6563 * i for i in range(1, 30)]          # 9x alias of a real signal stays known
    assert match(13, alias, index([long]))["status"] == "known"
