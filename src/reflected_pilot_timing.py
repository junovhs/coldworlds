"""Verify and summarize reflected-pilot workload without scoring detections."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
from statistics import median

from src.reflected_noise_score import ids, load_records, sha


def audit(root, expected=32):
    target_list = root / "pilot32-targets.txt"
    wanted = ids(target_list)
    pilot, replay = root / "pilot32", root / "full256"
    if len(wanted) != expected or not wanted <= ids(root / "full256-targets.txt"):
        raise ValueError("Pilot target list does not match the full cohort")
    if (pilot / "HALT.json").exists() or (pilot / "DONE").read_text().strip() != "done" or any(
        (pilot / f"{kic}.log").read_bytes().strip() for kic in wanted
    ):
        raise ValueError("Pilot marker or worker logs need review")
    records, hashes = load_records(pilot, wanted, full=True, require_all=True)
    if any(sha((replay / name).read_bytes()) != checksum for name, checksum in hashes.items()):
        raise ValueError("Full run did not preserve all pilot receipt bytes")
    points = []
    for kic, row in sorted(records.items()):
        elapsed = row["runtime_s"]
        if type(elapsed) not in (float, int) or not math.isfinite(elapsed) or elapsed <= 0:
            raise ValueError(f"Invalid runtime: {kic}")
        points.append({"kic": kic, "passes": len(row["periodic"]["peaks"]), "worker_seconds": elapsed})
    grouped = defaultdict(list)
    for row in points:
        grouped[row["passes"]].append(row["worker_seconds"])
    return {
        "schema": "coldworlds.reflected-pilot-timing.v1",
        "target_list_sha256": sha(target_list.read_bytes()), "pilot_receipt_sha256": hashes,
        "checked_pilot_receipts": len(points), "identical_full_run_copies": len(points),
        "median_worker_seconds": round(median(p["worker_seconds"] for p in points), 2),
        "by_pass_count": [
            {"passes": count, "stars": len(values), "min_seconds": min(values),
             "median_seconds": round(median(values), 2), "max_seconds": max(values)}
            for count, values in sorted(grouped.items())
        ],
        "points": points,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    args = p.parse_args()
    print(json.dumps(audit(args.root), indent=2, allow_nan=False))
