"""Reproducibly freeze the approved CAL-04 full-search cohort."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path

from src.hosts_readiness import inventory_one
from src.scramble_pilot_targets import SEED, eligible_prefix, load_groups, select

PILOT = Path("shards/P1-CAL-scramble-pilot-metadata.json")
USED = {
    "scramble_pilot": Path("docs/reports/P1-CAL-NULL/scramble32-targets.txt"),
    "reflected_pilot": Path("docs/reports/P1-CAL-NULL/pilot32-targets.txt"),
    "reflected_full": Path("docs/reports/P1-CAL-NULL/full256-targets.txt"),
    "speed_pilot": Path("shards/P1-KEP-01-pilot.json"),
    "readiness_repilot": Path("shards/READY-01-repilot32.json"),
    "controls": Path("docs/reports/PIPE-01/control-targets.json"),
    "host_plan": Path("shards/P1-HOSTS-targets.json"),
}


def build(root, coverage=None, *, size=500):
    groups, sources = load_groups(root)
    ranked, counts = eligible_prefix(groups)
    pilot = json.loads((root / PILOT).read_bytes())
    more = {}
    for name, p in USED.items():
        blob = (root / p).read_bytes()
        if name == "host_plan":
            rows = [int(k) for k in json.loads(blob)["host_ids"]]
        elif p.suffix == ".json":
            rows = [r["archive_id"] for r in json.loads(blob)["targets"] if r["mission"] == "Kepler"]
        else:
            rows = list(map(int, blob.split()))
        more[name] = set(rows)
        sources[name] = {"path": str(p), "sha256": hashlib.sha256(blob).hexdigest(), "unique_ids": len(more[name])}
    if more["scramble_pilot"] != {r["kic"] for r in pilot["selected_archive_metadata"]}:
        raise ValueError("Scramble-pilot list differs from the frozen metadata")
    used = set.union(*more.values())
    fresh = [k for k in ranked if k not in used]
    if coverage is None:
        coverage = {}
        with ThreadPoolExecutor(max_workers=16) as pool:
            for start in range(0,len(fresh),32):
                coverage.update(pool.map(inventory_one,fresh[start:start+32]))
                if sum(len(q) >= 8 for q in coverage.values()) >= size:
                    break
    selected = select(fresh, coverage, size=size)
    return {
        "schema": "coldworlds.cal04-scramble500-targets.v1", "rank_seed": SEED,
        "quarter_coverage": "Positive-sized archived products; worker still verifies distinct usable quarters",
        "minimum_archived_quarters": 8, "sources": sources,
        "counts": counts | {"after_additional_exclusions": len(fresh), "metadata_checked": len(coverage),
                             "selected": len(selected)},
        "coverage_prefix": list(map(list, coverage.items())), "selected_archive_metadata": selected,
        "year_block_counts": {str(k): v for k,v in sorted(Counter(len(r["year_blocks"]) for r in selected).items())},
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path("."))
    p.add_argument("--replay", type=Path)
    a = p.parse_args()
    prior = json.loads(a.replay.read_bytes()) if a.replay else None
    data = build(a.root, None if prior is None else dict(prior["coverage_prefix"]))
    if prior is not None and data != prior:
        raise SystemExit("Frozen sample failed offline replay")
    print(json.dumps(data, indent=2))
