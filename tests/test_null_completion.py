import json

import pytest

from src.null_completion import finalize


def arrange(tmp_path):
    out = tmp_path / "run"
    out.mkdir()
    targets = tmp_path / "targets"
    targets.write_text("123\n234\n")
    for target in (123, 234):
        (out/f"{target}.json").write_text(json.dumps(
            {"archive_id": target, "search": "full", "periodic": {"peaks": [{"sde": 8}]}}))
    return out, targets


def test_null_seal_checks_target_count_and_hashes(tmp_path):
    out, targets = arrange(tmp_path)
    assert finalize(out, targets, 0)
    seal = json.loads((out/"DONE").read_bytes())
    assert seal["valid_count"] == 2
    assert set(seal["receipts"]) == {"123.json", "234.json"}
    assert not (out/"HALT.json").exists()
    with pytest.raises(ValueError, match="existing final marker"):
        finalize(out, targets, 0)


def test_missing_receipt_blocks_even_on_exit_zero(tmp_path):
    out, targets = arrange(tmp_path)
    (out/"234.json").unlink()
    assert not finalize(out, targets, 0)
    assert not (out/"DONE").exists()
    assert json.loads((out/"HALT.json").read_bytes())["missing"] == ["234.json"]


def test_worker_failure_prevents_done_even_if_receipts_exist(tmp_path):
    out, targets = arrange(tmp_path)
    (out/"234.log").write_text("Segmentation fault (core dumped)\n")
    assert not finalize(out, targets, 123)
    failure = json.loads((out/"HALT.json").read_bytes())
    assert failure["worker_exit"] == 123 and failure["failed_logs"] == ["234.log"]
    assert not (out/"DONE").exists()
