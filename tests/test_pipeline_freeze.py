import json

import src.pipeline_freeze as pf


def test_committed_v1_pipeline_freeze_is_intact():
    problems = pf.verify_freeze(pf.DEFAULT_FREEZE_PATH)
    assert problems == []


def test_pipeline_freeze_catches_tampered_file_or_window_override(tmp_path, monkeypatch):
    doc = json.loads((tmp_path / "m.json").write_text(
        open(pf.DEFAULT_FREEZE_PATH).read()
    ) and (tmp_path / "m.json").read_text())
    doc["files"]["requirements-grind.lock"] = "0" * 64
    tampered = tmp_path / "tampered.json"
    tampered.write_text(json.dumps(doc))
    probs = pf.verify_freeze(tampered)
    assert any("requirements-grind.lock" in p for p in probs)

    monkeypatch.setenv("COLDWORLDS_WOTAN_WINDOW", "1.5")
    probs_env = pf.verify_freeze(pf.DEFAULT_FREEZE_PATH)
    assert any("COLDWORLDS_WOTAN_WINDOW" in p for p in probs_env)
