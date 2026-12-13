import hashlib
import json

import pytest

from src import host_tess_sectors as hts


def raw(kic, results=None, error=None, http=200):
    if error:
        return {"kic": kic, "url": "u", "http": None, "body": None, "sha256": None, "error": error}
    body = json.dumps({"results": results})
    return {"kic": kic, "url": "u", "http": http, "body": body,
            "sha256": hashlib.sha256(body.encode()).hexdigest(), "error": None}


def sec(s, cam=1, ccd=1):
    return {"sectorName": f"tess-s{s:04d}-{cam}-{ccd}", "sector": f"{s:04d}", "camera": str(cam), "ccd": str(ccd)}


def test_parse_sorts_and_dedupes_sectors():
    got = hts.parse(raw(1, [sec(41, 2, 3), sec(14, 2, 3), sec(41, 2, 3)]))
    assert got == [{"sector": 14, "camera": 2, "ccd": 3}, {"sector": 41, "camera": 2, "ccd": 3}]


def test_empty_answer_is_verified_zero_but_failure_is_unknown():
    assert hts.parse(raw(1, [])) == []
    assert hts.parse(raw(1, error="ReadTimeout")) is None
    assert hts.parse(raw(1, [sec(14)], http=500)) is None


def test_tampered_body_is_refused():
    r = raw(1, [sec(14)])
    r["body"] = r["body"].replace("14", "15")
    with pytest.raises(ValueError):
        hts.parse(r)


def test_two_detectors_in_one_sector_is_refused():
    with pytest.raises(ValueError):
        hts.parse(raw(1, [sec(14, 1, 1), sec(14, 2, 1)]))


def test_build_counts_and_keeps_unknown_distinct():
    roster = {1: (290.0, 45.0), 2: (291.0, 46.0), 3: (292.0, 47.0)}
    t = hts.build(roster, {1: raw(1, [sec(14), sec(15)]), 2: raw(2, [])}, "x")
    assert t["counts"] == {"hosts": 3, "known": 2, "unknown": 1, "verified_zero": 1,
                           "median_sectors": 2, "max_sector_seen": 15}
    assert t["unknown"] == [3]
    assert [r["n_sectors"] for r in t["rows"]] == [2, 0, None]


def test_offline_rebuild_is_byte_identical(tmp_path):
    tic = {"hosts": {"1": {"status": "matched", "ra": 290.0, "dec": 45.0},
                     "2": {"status": "matched", "ra": 291.0, "dec": 46.0}}}
    tp = tmp_path / "tic.json"
    tp.write_text(json.dumps(tic))
    out = tmp_path / "s.json"
    (tmp_path / "s-raw.jsonl").write_text(
        "".join(json.dumps(r, sort_keys=True) + "\n" for r in (raw(1, [sec(14)]), raw(2, []))))
    hts.main([str(tp), str(out), "--from-raw"])
    first = out.read_bytes()
    hts.main([str(tp), str(out), "--from-raw"])
    assert out.read_bytes() == first
    assert json.loads(first)["counts"]["known"] == 2
