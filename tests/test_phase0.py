"""Phase 0 verification tests for ColdWorlds."""

from __future__ import annotations

import json
from pathlib import Path

from src.controls import solve_duotransit_aliases

ROOT = Path(__file__).resolve().parent.parent


def test_duotransit_alias_pruning():
    # Two dips 200 days apart; an observed window covers days 90..110, which must prune k=2 (P=100 d, mid=100 d)
    aliases = solve_duotransit_aliases(
        t1=0.0,
        t2=200.0,
        min_period=40.0,
        observed_windows=[(90.0, 110.0)],
    )
    by_k = {a["k"]: a for a in aliases}
    assert set(by_k.keys()) == {1, 2, 3, 4, 5}
    assert by_k[1]["period_days"] == 200.0 and not by_k[1]["ruled_out_by_window"]
    assert by_k[2]["period_days"] == 100.0 and by_k[2]["ruled_out_by_window"]
    assert by_k[4]["period_days"] == 50.0 and by_k[4]["ruled_out_by_window"]
    assert by_k[3]["period_days"] == round(200.0 / 3.0, 6) and not by_k[3]["ruled_out_by_window"]


def test_frozen_control_bench_integrity():
    bench = json.loads((ROOT / "controls/benchmark_v1.json").read_text(encoding="utf-8"))
    assert bench["count"] == 20
    assert len(bench["controls"]) == 20
    names = {c["pl_name"] for c in bench["controls"]}
    assert "KOI-351 h" in names and "TOI-4600 c" in names
    assert all(c["pl_orbper_days"] >= 50.0 for c in bench["controls"])
    assert sum(1 for c in bench["controls"] if c.get("gaia_dr4_source_id")) == 20


def test_manifests_and_status_valid():
    status = json.loads((ROOT / "docs/status.json").read_text(encoding="utf-8"))
    manifest = json.loads((ROOT / "shards/manifest.json").read_text(encoding="utf-8"))
    preds = json.loads((ROOT / "predictions/active.json").read_text(encoding="utf-8"))
    assert status["metrics"]["controls_frozen"] == 20
    ids = [s["id"] for s in manifest["shards"]]
    assert len(ids) == len(set(ids)), "duplicate shard ids"
    assert {s["status"] for s in manifest["shards"]} <= {"pending", "running", "verified", "blocked", "cancelled"}
    # The Phase 1 rewrite (DEC-07) cancelled the 10,000-star Kepler and five-sector TESS shards for good.
    retired = [s for s in manifest["shards"] if s["id"].startswith(("P1-KEP-", "P1-TESS-S"))]
    assert retired and all(s["status"] == "cancelled" for s in retired)
    assert "predictions" in preds


def test_status_carries_what_the_public_site_reads():
    """The site renders these fields; a missing or dangling one would show stale or blank text (SITE-03)."""
    status = json.loads((ROOT / "docs/status.json").read_text(encoding="utf-8"))
    assert status["phase1_step"] in {"P1-CTRL", "P1-READY", "P1-CAL", "P1-VET", "P1-GATE", "PHASE2"}   # the site's road (DEC-17)
    ready = status["readiness"]                                       # the public R1-R10 checklist (SITE-09)
    assert set(ready) == {f"R{i}" for i in range(1, 11)}
    for item in ready.values():
        assert item["state"] in {"met", "scoring", "measuring", "work"}
        if item["state"] == "met":                                    # never ticked without a checkable file
            assert (ROOT / item["receipt"]).exists()
    assert status["now"]["title"] and status["now"]["detail"]
    assert status["summary"] and all(r["q"] and r["a"] for r in status["summary"])   # plain-words big picture (SITE-08)
    score_path = ROOT / "docs" / status["bench"]["score"]
    score = json.loads(score_path.read_text(encoding="utf-8"))
    assert score["total"] == 20 and len(score["controls"]) == 20
    assert status["bench"]["attempts"] >= 1
    assert set(status["gate"]) == {"curves_calibrated", "phase2_plan_approved"}
    assert isinstance(status["circulars"], list)
