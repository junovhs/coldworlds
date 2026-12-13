import json

from src import host_tic


def _row(tic, kic, disp=None, tmag=12.0, contam=0.01):
    return {"ID": tic, "KIC": kic, "Tmag": tmag, "e_Tmag": 0.006, "contratio": contam, "ra": 290.0, "dec": 40.0,
            "Teff": 5700, "rad": 1.0, "disposition": disp, "duplicate_id": None, "objType": "STAR", "GAIA": "1"}


def test_choose_statuses():
    rows = [_row(1, 10), _row(2, 20, "DUPLICATE"), _row(3, 20), _row(4, 30), _row(5, 30), _row(6, 40, "ARTIFACT")]
    out = host_tic.choose([10, 20, 30, 40, 50], rows)
    assert out["10"]["status"] == "matched" and out["10"]["tic"] == 1
    assert out["20"]["status"] == "matched" and out["20"]["tic"] == 3 and out["20"]["rejected"] == [2]
    assert out["30"]["status"] == "ambiguous" and out["30"]["candidates"] == [4, 5] and "tic" not in out["30"]
    assert out["40"]["status"] == "unmatched" and out["40"]["rejected"] == [6]
    assert out["50"] == {"status": "unmatched", "n_rows": 0, "rejected": []}
    assert out["10"]["flagged"] is False


def test_split_row_is_matched_but_flagged():
    out = host_tic.choose([60], [_row(7, 60, "SPLIT")])
    assert out["60"]["status"] == "matched" and out["60"]["tic"] == 7 and out["60"]["flagged"] is True


def test_build_offline_is_deterministic(tmp_path):
    roster = tmp_path / "r.json"
    roster.write_text(json.dumps({"host_ids": [20, 10]}))
    rows = [_row(3, 20), _row(1, 10, contam=None)]
    a = host_tic.build(roster, rows=list(rows))
    b = host_tic.build(roster, rows=list(reversed(rows)))
    assert a == b
    assert a["counts"] == {"matched": 2, "unmatched": 0, "ambiguous": 0, "flagged": 0}
    assert a["matched_without_contratio"] == 1


def test_clean_handles_masked_and_nan():
    assert host_tic._clean(float("nan")) is None
    assert host_tic._clean("  ") is None
    assert host_tic._clean(b"DUPLICATE") == "DUPLICATE"
