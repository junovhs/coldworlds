"""Screen the released calibration pool against the live NASA KOI archive."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path

from src.vetting import run_kepler_screen_records


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def verified_inputs(pool, seal, bundle):
    if sha(bundle) != seal["bundle_sha256"] or pool["bundle_sha256"] != seal["bundle_sha256"]:
        raise ValueError("Pool and compressed bundle must match the run seal")
    targets = {row["kic"]: row for row in pool["records"]}
    if len(targets) != len(pool["records"]) or len(targets) != pool["selected_stars"]:
        raise ValueError("Pool counts do not match")
    if not all(row["meets_eight_quarters"] and row["quarters"] >= 8 for row in targets.values()):
        raise ValueError("Archive coverage does not meet the eight-quarter requirement")
    records = {}
    for line in gzip.decompress(bundle).splitlines():
        rec = json.loads(line)
        k = rec["archive_id"]
        if k not in targets:
            continue
        if k in records or sha(line) != seal["receipts"][f"{k}.json"]:
            raise ValueError(f"Receipt hash mismatch or duplicate for KIC {k}")
        records[k] = line
    if set(records) != set(targets):
        raise ValueError("A pool record is missing from the sealed bundle")
    expected = {}
    for k, row in targets.items():
        for peak in row["peaks"]:
            expected[k, peak["iteration"]] = (peak["period_days"], sha(records[k]))
    return [records[k] for k in targets], expected


def audit(pool_blob, seal_blob, bundle):
    pool = json.loads(pool_blob)
    receipts, expected = verified_inputs(pool, json.loads(seal_blob), bundle)
    r = run_kepler_screen_records(receipts)
    got = {(x["kic"], x["iteration"]): (x["period_days"], x["input_sha256"]) for x in r["screens"]}
    if got != expected:
        raise ValueError("An initial-screen result does not match the sealed input")
    return dict(r, input_pool_sha256=sha(pool_blob), bundle_sha256=pool["bundle_sha256"],
                star_count=len(receipts), peak_count=len(r["screens"]),
                counts_by_peak=dict(Counter(x["outcome"] for x in r["screens"])),
                stars_remaining_unvetted=len({x["kic"] for x in r["screens"] if x["outcome"] == "unvetted"}))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pool", type=Path)
    p.add_argument("seal", type=Path)
    p.add_argument("bundle", type=Path)
    a = p.parse_args()
    print(json.dumps(audit(a.pool.read_bytes(), a.seal.read_bytes(), a.bundle.read_bytes()), indent=2, allow_nan=False))
