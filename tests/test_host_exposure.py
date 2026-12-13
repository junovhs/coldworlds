import csv
import json
from pathlib import Path

from src.purity_forecast import eligible_hosts


def test_host_exposure_manifest_covers_all_roster_hosts_and_matches_eligible_count():
    roster = set(json.loads(Path("shards/P1-HOSTS-targets.json").read_text())["host_ids"])
    summary = json.loads(Path("docs/reports/GATE-03/host-exposure.json").read_text())
    with open("docs/reports/GATE-03/host-exposure.csv", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == len(roster) == 3521
    assert {int(r["kic"]) for r in rows} == roster
    assert summary["counts"]["selection_eligible"] == eligible_hosts()["eligible"] == 3278
    assert summary["counts"]["usable_cadences_verified"] == 3521
    assert summary["counts"]["crowdsap_verified"] == 3521
    assert summary["counts"]["calv_null_inspected"] == 0
