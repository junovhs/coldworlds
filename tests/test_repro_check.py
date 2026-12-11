import json

import pytest

from src.repro_check import compare, select


def receipt(kic, sde=20.0, period=200.0, snrs=(9.0, 9.0, 9.0, 9.0)):
    return {"status": "ok", "archive_id": kic, "periodic": {"peaks": [
        {"period_days": period, "sde": sde, "vetting": {"snr_per_transit": list(snrs)}},
        {"period_days": 55.0, "sde": 8.0, "vetting": {"snr_per_transit": [2.0, 1.0, 1.0]}}]}}


def write(run, kind, kic, r):
    p = run / kind / f"{kic}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(r))


@pytest.mark.parametrize("change,reproduces", [
    ({}, True),
    ({"sde": 20.05}, True),
    ({"sde": 20.2}, False),                      # SDE moved by more than 0.1
    ({"period": 200.0 * (1 + 2e-4)}, False),     # period moved by more than 1e-4
    ({"snrs": (9.0, 9.0, 1.0, 1.0)}, False),     # candidate lost
])
def test_rerun_must_match_peaks_and_candidates(tmp_path, change, reproduces):
    a, b = tmp_path / "a", tmp_path / "b"
    write(a, "plain", 1, receipt(1))
    write(b, "plain", 1, receipt(1, **change))
    (tmp_path / "jobs").write_text("plain 1\n")
    out = compare(a, b, tmp_path / "jobs")
    assert out["passes"] is reproduces


def test_a_missing_rerun_receipt_fails(tmp_path):
    write(tmp_path / "a", "inject", 2, receipt(2))
    (tmp_path / "jobs").write_text("inject 2\n")
    assert not compare(tmp_path / "a", tmp_path / "b", tmp_path / "jobs")["passes"]


def test_subset_is_seeded_and_has_the_required_mix(tmp_path):
    run = tmp_path / "run"
    lines = []
    for i in range(80):
        write(run, "inject", 100 + i, receipt(100 + i)); lines.append(f"inject {100 + i}")
    for i in range(40):
        write(run, "plain", 300 + i, receipt(300 + i)); lines.append(f"plain {300 + i}")
    for i in range(500):
        write(run, "reflect", 1000 + i, receipt(1000 + i)); lines.append(f"reflect {1000 + i}")
    (tmp_path / "q").write_text("\n".join(lines) + "\nscramble 9\n")     # 9 never ran: excluded
    (tmp_path / "k").write_text("\n".join(str(300 + i) for i in range(25)))
    jobs = select(run, tmp_path / "q", tmp_path / "k")
    assert jobs == select(run, tmp_path / "q", tmp_path / "k") and len(set(jobs)) == 500
    assert sum(k == "inject" for k, _ in jobs) == 50
    assert sum(k == "plain" and int(c) < 325 for k, c in jobs) == 20
    assert ("scramble", "9") not in jobs
