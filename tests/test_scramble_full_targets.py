import json
from pathlib import Path

from src.scramble_full_targets import PILOT, build

ROOT = Path(__file__).resolve().parents[1]


def test_scramble_cohort_replays_and_keeps_pilot_out():
    raw = (ROOT / "shards/P1-CAL-scramble500-metadata.json").read_text()
    saved = json.loads(raw)
    assert build(ROOT, dict(saved["coverage_prefix"])) == saved
    ids = [r["kic"] for r in saved["selected_archive_metadata"]]
    assert len(ids) == len(set(ids)) == 500
    assert [int(v) for v in (ROOT / "shards/P1-CAL-scramble500-targets.txt").read_text().split()] == ids
    pilot = json.loads((ROOT / PILOT).read_text())
    assert set(ids).isdisjoint(r["kic"] for r in pilot["selected_archive_metadata"])
    assert min(len(v["product_quarters"]) for v in saved["selected_archive_metadata"]) >= 8
