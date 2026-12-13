import json

import numpy as np

from src import host_metadata, host_windows


def _receipt(run, kic, quarters=17):
    # one contiguous run per quarter of ~89 d, Kepler long cadence
    segs = []
    for q in range(quarters):
        a = 131.5 + q * 93.0
        n = int(89.0 / 0.020434)
        segs.append([round(a, 6), round(a + (n - 1) * 0.020434, 6), n])
    d = {"schema": host_metadata.SCHEMA, "kic": kic, "status": "ok",
         "products": [{"quarter": q + 1} for q in range(quarters)],
         "n_cadences": sum(s[2] for s in segs), "segments": segs}
    (run / f"{kic}.json").write_text(json.dumps(d))


def _setup(tmp_path, kics=(11, 22), quarters=(17, 6)):
    run = tmp_path / "run"
    run.mkdir()
    for k, q in zip(kics, quarters):
        _receipt(run, k, q)
    (run / "queue.txt").write_text("\n".join(map(str, kics)) + "\n")
    roster = tmp_path / "roster.json"
    roster.write_text(json.dumps({"host_ids": list(kics)}))
    assert host_metadata.seal(run, run / "queue.txt")
    return run, roster


def test_full_seal_gives_one_row_per_host(tmp_path):
    run, roster = _setup(tmp_path)
    body = host_windows.build(run, roster)
    assert body["seal_problems"] == [] and body["missing"] == []
    assert [r["kic"] for r in body["rows"]] == [11, 22]
    long, short = body["rows"]
    assert long["kepler_window3"] > short["kepler_window3"]  # 17 quarters vs 6 quarters
    assert short["window_600_730"] == 0.0  # 6 quarters (~550 d) can't hold three 600-730 d transits
    assert set(long) >= {"window_300_450", "window_450_600", "window_600_730", "receipt_sha256"}


def test_rebuild_is_byte_identical(tmp_path):
    run, roster = _setup(tmp_path)
    assert host_windows.build(run, roster)["rows_sha256"] == host_windows.build(run, roster)["rows_sha256"]


def test_tampered_receipt_is_reported_and_dropped(tmp_path):
    run, roster = _setup(tmp_path)
    p = run / "22.json"
    d = json.loads(p.read_text())
    d["segments"] = d["segments"][:3]
    d["n_cadences"] = sum(s[2] for s in d["segments"])
    p.write_text(json.dumps(d))
    body = host_windows.build(run, roster)
    assert "22: receipt changed since seal" in body["seal_problems"]
    assert body["missing"] == [22] and [r["kic"] for r in body["rows"]] == [11]


def test_roster_mismatch_and_missing_done(tmp_path):
    run, roster = _setup(tmp_path)
    roster.write_text(json.dumps({"host_ids": [11, 22, 33]}))
    body = host_windows.build(run, roster)
    assert "queue differs from roster" in body["seal_problems"] and body["missing"] == [33]
    (run / "DONE").unlink()
    assert host_windows.build(run, roster)["n_rows"] == 0
