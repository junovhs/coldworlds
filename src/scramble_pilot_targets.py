"""Freeze metadata for CAL-04; this is deliberately not a search launcher."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path

from src.hosts_readiness import inventory_one

SEED = "coldworlds-cal04-pilot-v1"
REPORT = Path("docs/reports/P1-CAL-scramble-pilot-readiness")
SOURCES = {
    "base": ("shards/P1-KEP-01.json", 2500),
    "calibration": ("shards/P1-CAL.json", 500),
    "tuning_a": ("docs/reports/READY-01/inverted-smoke-targets.txt", 8),
    "tuning_b": ("docs/reports/READY-01/inverted-extension-targets.txt", 58),
    "confirmation": ("docs/reports/READY-01/flipped-confirm-targets.txt", 320),
    "koi": (REPORT / "koi-ids.csv.gz", 8000),
    "eb": (REPORT / "kepler-eb.csv.gz", 2800),
}
KOI_ENDPOINT = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"
KOI_QUERY = "select distinct kepid from cumulative where kepid is not null order by kepid"
EB_ENDPOINT = "https://keplerebs.villanova.edu/"
KEPLER_BUCKET = "s3://stpubdata/kepler/public/lightcurves/"


def ranked(ids):
    return sorted(ids, key=lambda k: (hashlib.sha256(f"{SEED}:{k}".encode()).digest(), k))


def eligible_prefix(groups):
    base = groups["base"]
    previous = set.union(*(groups[k] for k in ("calibration", "tuning_a", "tuning_b", "confirmation")))
    if not previous <= base:
        raise ValueError("Known search cohorts do not match the frozen base")
    fresh = base - previous
    koi = fresh & groups["koi"]
    eb = fresh & groups["eb"]
    return ranked(fresh - koi - eb), {
        "base": len(base), "previously_searched": len(previous), "fresh": len(fresh),
        "known_koi": len(koi), "known_eb": len(eb), "known_koi_and_eb": len(koi & eb),
        "after_catalogue_exclusions": len(fresh - koi - eb),
    }


def select(ids, coverage, size=32):
    if list(coverage) != ids[:len(coverage)]:
        raise ValueError("Coverage must be an uninterrupted prefix of the ranked fresh IDs")
    chosen = []
    for kic, quarters in coverage.items():
        if not isinstance(quarters, list) or quarters != sorted(set(quarters)) or any(
            type(q) is not int or not 0 <= q <= 17 for q in quarters
        ):
            raise ValueError(f"Invalid quarter list for KIC {kic}")
        if len(quarters) >= 8:
            chosen.append({"kic": kic, "product_quarters": quarters,
                           "year_blocks": sorted({q // 4 for q in quarters})})
    if len(chosen) < size:
        raise ValueError(f"Only {len(chosen)} eligible stars in checked metadata")
    return chosen[:size]


def load_groups(root):
    groups, receipts = {}, {}
    for name, (path, minimum) in SOURCES.items():
        raw = (root / path).read_bytes()
        payload = gzip.decompress(raw) if str(path).endswith(".gz") else raw
        if str(path).endswith(".json"):
            targets = json.loads(payload)["targets"]
            if any(r["mission"] != "Kepler" for r in targets):
                raise ValueError(f"Non-Kepler row in {name}")
            rows = [int(r["archive_id"]) for r in targets]
        elif name == "koi":
            reader = csv.DictReader(payload.decode().splitlines())
            if reader.fieldnames != ["kepid"]:
                raise ValueError("Unexpected cumulative catalogue header")
            rows = [int(row["kepid"]) for row in reader]
        elif name == "eb":
            lines = payload.decode().splitlines()
            if not any(line.startswith("#KIC,period,") for line in lines):
                raise ValueError("Unexpected eclipsing-binary catalogue header")
            rows = [int(row[0]) for row in csv.reader(lines) if row and not row[0].startswith("#")]
        else:
            rows = list(map(int, payload.split()))
        groups[name] = set(rows)
        unique = len(groups[name])
        catalogue = name in {"koi", "eb"}
        complete = unique >= minimum if catalogue else unique == len(rows) == minimum
        if not complete or min(rows, default=0) < 1:
            raise ValueError(f"Incomplete or invalid input: {name}")
        receipts[name] = {"path": str(path), "rows": len(rows), "unique_ids": len(groups[name]),
                          "payload_sha256": hashlib.sha256(payload).hexdigest()}
    return groups, receipts


def build(root, *, observed_at, coverage=None):
    groups, receipts = load_groups(root)
    ids, counts = eligible_prefix(groups)
    if coverage is None:
        coverage = {}
        with ThreadPoolExecutor(max_workers=12) as pool:
            for i in range(0, len(ids), 40):
                coverage.update(pool.map(inventory_one, ids[i:i+40]))
                if sum(len(q) >= 8 for q in coverage.values()) >= 32:
                    break
    chosen = select(ids, coverage)
    return {
        "schema": "coldworlds.cal04-pilot-metadata.v1", "launch_ready": False,
        "real_search_started": False, "usable_cadences_verified": False,
        "observed_at": observed_at, "rank_seed": SEED,
        "sources": {"koi_endpoint": KOI_ENDPOINT, "koi_query": KOI_QUERY,
                    "eb_catalogue": EB_ENDPOINT, "eb_revision": "2019-08-08",
                    "s3_prefix": KEPLER_BUCKET, "inputs": receipts},
        "counts": counts | {"metadata_checked": len(coverage),
                            "below_eight_product_quarters": sum(len(q) < 8 for q in coverage.values()),
                            "selected": len(chosen)},
        "coverage_prefix": [[kic, quarters] for kic, quarters in coverage.items()],
        "year_block_counts": {str(k): v for k, v in sorted(Counter(len(r["year_blocks"]) for r in chosen).items())},
        "selected_archive_metadata": chosen,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path("."))
    p.add_argument("--observed-at", required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--verify", type=Path, help="Rebuild using the stored S3 listing, offline")
    a = p.parse_args()
    prior = json.loads(a.verify.read_text()) if a.verify else None
    coverage = None if prior is None else dict(prior["coverage_prefix"])
    out = build(a.root, observed_at=a.observed_at, coverage=coverage)
    a.output.write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()
