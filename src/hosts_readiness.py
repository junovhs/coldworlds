"""Build a Kepler host metadata inventory without downloading light curves."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import time

import requests

from src.stream_check import list_open_data_keys

# MAST CBV table lists the DR25 long-cadence timestamp for each quarter.
SUFFIXES = dict(zip("""
2009131105131 2009166043257 2009259160929 2009350155506 2010078095331
2010174085026 2010265121752 2010355172524 2011073133259 2011177032512
2011271113734 2012004120508 2012088054726 2012179063303 2012277125453
2013011073258 2013098041711 2013131215648
""".split(), range(18)))
SUFFIXES["2010009091648"] = 4  # Extra Q4 product verified in the CAL audit.

TAP_QUERY = ("select kepid,kepoi_name,koi_disposition,koi_period,koi_quarters "
             "from cumulative where koi_disposition in ('CONFIRMED','CANDIDATE') "
             "order by kepid,kepoi_name")


def quarter_ids(kic, rows):
    """Count distinct positive-sized LC products, not duplicate suffixes."""
    result = set()
    for row in rows:
        name = Path(row["key"]).name
        if not name.endswith("_llc.fits"):
            continue
        m = re.fullmatch(r"kplr(\d{9})-(\d{13})_llc\.fits", name)
        if not m or int(m[1]) != kic or m[2] not in SUFFIXES:
            raise ValueError(f"Unrecognized Kepler product for KIC {kic}: {name}")
        if row["size_bytes"] > 0:
            result.add(SUFFIXES[m[2]])
    return sorted(result)


def inventory_one(kic):
    target = f"{kic:09d}"
    prefix = f"kepler/public/lightcurves/{target[:4]}/{target}/"
    for attempt in range(3):
        try:
            rows = list_open_data_keys(prefix, max_keys=1000)
            if len(rows) >= 1000:
                raise ValueError(f"Listing may be truncated for KIC {kic}")
            return kic, quarter_ids(kic, rows)
        except requests.RequestException:
            if attempt == 2:
                raise
            time.sleep(0.25 * (attempt + 1))


KNOWN_HANSEN_HOSTS = frozenset({12406749, 5113822, 4067925, 5005121})
MIN_QUARTERS = 8


def freeze(koi_path, inventory_path, controls_path, benchmark_path):
    """Keep the explicit membership receipt separate from launch inputs."""
    csv_bytes = koi_path.read_bytes()
    if koi_path.suffix == ".gz":
        csv_bytes = gzip.decompress(csv_bytes)
    hosts = {int(r["kepid"]) for r in csv.DictReader(csv_bytes.decode().splitlines())
             if r["koi_disposition"] in {"CONFIRMED", "CANDIDATE"}}
    raw = inventory_path.read_bytes()
    if inventory_path.suffix == ".gz":
        raw = gzip.decompress(raw)
    inventory = json.loads(raw)
    if inventory["koi_csv_sha256"] != hashlib.sha256(csv_bytes).hexdigest():
        raise ValueError("Coverage and KOI catalogue snapshots differ")
    coverage = {int(k): v for k, v in inventory["coverage"].items()}
    if hosts != coverage.keys():
        raise ValueError("Coverage does not match catalogue host IDs")
    if any(list(q) != sorted(set(q)) or set(q) - set(range(18)) for q in coverage.values()):
        raise ValueError("Invalid quarter list")
    raw_controls = controls_path.read_bytes()
    controls = json.loads(raw_controls)
    if controls["benchmark_sha256"] != hashlib.sha256(benchmark_path.read_bytes()).hexdigest():
        raise ValueError("Control resolver does not reference the frozen benchmark")
    control_ids = {t["archive_id"] for t in controls["targets"] if t["mission"] == "Kepler"}
    short = {k for k, q in coverage.items() if len(q) < MIN_QUARTERS}
    eligible = hosts - short
    benchmark_hosts = eligible & control_ids
    explicit_prior_hosts = (eligible - benchmark_hosts) & KNOWN_HANSEN_HOSTS
    remaining = eligible - benchmark_hosts - explicit_prior_hosts
    return {
        "schema": "coldworlds.p1-hosts-readiness.v1",
        "launch_ready": False,
        "blockers": ["prior_search_overlap_unresolved", "cadence_preflight_pending",
                     "science_review_pending", "CAL-02", "PIPE-02", "pilot_pending"],
        "tap_query": TAP_QUERY,
        "koi_csv_sha256": inventory["koi_csv_sha256"],
        "inventory_sha256": hashlib.sha256(raw).hexdigest(),
        "control_targets_sha256": hashlib.sha256(raw_controls).hexdigest(),
        "benchmark_sha256": controls["benchmark_sha256"],
        "min_long_cadence_quarters": MIN_QUARTERS,
        "coverage_kind": "archive product presence (cadence usability unverified)",
        "catalogue_hosts": len(hosts),
        "coverage_histogram": {str(q): n for q, n in sorted(Counter(map(len, coverage.values())).items())},
        "short_coverage_ids": sorted(short),
        "benchmark_overlap_ids": sorted(hosts & control_ids),
        "benchmark_exclusions_after_coverage": sorted(benchmark_hosts),
        "hansen_dittmann": {"source": "https://arxiv.org/abs/2608.23425",
                           "reported_systems": 1605,
                           "exact_roster_available": False,
                           "explicit_exclusions_after_coverage": sorted(explicit_prior_hosts)},
        "host_count": len(remaining),
        "host_ids": sorted(remaining),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("koi_csv", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--freeze-from", type=Path, metavar="INVENTORY")
    parser.add_argument("--control-targets", type=Path)
    parser.add_argument("--benchmark", type=Path)
    args = parser.parse_args(argv)
    if args.freeze_from:
        if not args.control_targets or not args.benchmark:
            parser.error("Freezing requires --control-targets and --benchmark")
        result = freeze(args.koi_csv, args.freeze_from, args.control_targets, args.benchmark)
        args.output.write_text(json.dumps(result, indent=2) + "\n")
        return
    with args.koi_csv.open() as handle:
        hosts = sorted({int(r["kepid"]) for r in csv.DictReader(handle)
                        if r["koi_disposition"] in {"CONFIRMED", "CANDIDATE"}})
    if len(hosts) < 1000:
        raise ValueError("Archive response unexpectedly small")
    with ThreadPoolExecutor(max_workers=12) as pool:
        inventory = dict(pool.map(inventory_one, hosts))
    result = {"koi_csv_sha256": hashlib.sha256(args.koi_csv.read_bytes()).hexdigest(),
              "coverage": inventory}
    args.output.write_text(json.dumps(result, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
