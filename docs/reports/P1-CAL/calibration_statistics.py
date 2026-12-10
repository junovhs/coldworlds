"""Summarize verified CAL recovery, vetting workload, and separate first-pass stress data."""
import argparse
import hashlib
import json
from pathlib import Path

from scipy.stats import binomtest

from src.transit_consistency import passes, MIN_SDE

DEPTH_EDGES_PPM = [0, 1000, 5000, float("inf")]
PERIOD_EDGES_DAYS = [30, 100, 300, 701]
SDE_THRESHOLDS = [8, 10, MIN_SDE, 14, 16, 18, 20, 24, 30, 40]


def rate(count, total):
    if not total:
        return dict(count=count, total=total, fraction=None, ci95=None)
    ci = binomtest(count, total).proportion_ci(confidence_level=.95, method="exact")
    return dict(count=count, total=total, fraction=count / total, ci95=[ci.low, ci.high])


def bins(rows, key, edges):
    result = []
    for a, b in zip(edges, edges[1:]):
        subset = [r for r in rows if a <= key(r) < b]
        result.append(dict(lo=a, hi=b if b < float("inf") else None, **recovery(subset),
                           no_observed_dip=sum(r["observed"] == 0 for r in subset)))
    return result


def recovery(rows):
    return rate(sum(r["recovered_by"] is not None for r in rows), len(rows))


def summarize(audit, frozen_manifest, target_path, negatives):
    if not audit["sealed"]:
        raise ValueError("Cannot summarize from unsealed records")
    pool = audit["unmodified_vetting_pool"]
    inj = audit["injections"]
    cal_ids = {r["kic"] for r in audit["receipts"]}
    hard = set(cal_ids) - {r["kic"] for r in audit["below_eight"]}
    frozen_blob = frozen_manifest.read_bytes()
    if hashlib.sha256(frozen_blob).hexdigest() != audit["manifest_sha256"]:
        raise ValueError("Manifest does not match the audit")
    frozen_ids = {r["archive_id"] for r in json.loads(frozen_blob)["targets"]}
    if not cal_ids <= frozen_ids:
        raise ValueError("Audited archive ID does not appear in frozen manifest")
    completed = len(cal_ids)
    ids = [int(x) for x in target_path.read_text().split()]
    if len(ids) != 320 or len(set(ids)) != 320 or frozen_ids.intersection(ids):
        raise ValueError("Negatives are not the independent frozen 320-star cohort")
    peaks = []
    evidence = {}
    for k in ids:
        blob = (negatives / f"{k}.json").read_bytes()
        row = json.loads(blob)
        pks = row["periodic"]["peaks"]
        if (row["archive_id"] != k or len(pks) != 1
                or row["transform"] != "reflect_flattened_flux_about_median"):
            raise ValueError(f"Invalid first-pass negative receipt for KIC {k}")
        evidence[str(k)] = hashlib.sha256(blob).hexdigest()
        peaks.append(pks[0])
    def view(eligible):
        selected = [r for r in inj if r["kic"] in eligible]
        big_observed = [r for r in selected if r["truth"]["depth_approx"] >= .001 and r["observed"] >= 1]
        return dict(stars=len(eligible), completeness=recovery(selected),
                    observed_only=recovery([r for r in selected if r["observed"]]),
                    big_observed_injections=recovery(big_observed),
                    recovery_by_depth_ppm=bins(selected, lambda r: r["truth"]["depth_approx"] * 1e6, DEPTH_EDGES_PPM),
                    recovery_by_period_days=bins(selected, lambda r: r["truth"]["period_days"], PERIOD_EDGES_DAYS),
                    pool=rate(sum(p["kic"] in eligible for p in pool), len(eligible) - len(selected)))
    fixed = [k for k,p in zip(ids,peaks) if passes(p)]
    if set(fixed) != {10844478, 7635313}:
        raise ValueError("Independent frozen confirmation result did not reproduce")
    enrolled = view(cal_ids)
    big = enrolled["big_observed_injections"]["fraction"]
    workload = enrolled["pool"]["fraction"]
    return dict(verified_sealed=audit["seal_sha256"], bundle_sha256=audit["bundle_sha256"],
                completed_over_enrolled=rate(completed, len(frozen_ids)),
                all_completed=enrolled, at_least_eight_quarters=view(hard),
                run_plan_criteria_all_completed={
                    "complete_at_least_98pct": completed / len(frozen_ids) >= .98,
                    "vetting_pool_1_to_15pct": workload is not None and .01 <= workload <= .15,
                    "observable_big_injections_at_least_80pct": big is not None and big >= .80,
                    "stop_pool_above_15pct": workload is not None and workload > .15,
                    "all_injections_below_70pct": enrolled["completeness"]["fraction"] is not None
                    and enrolled["completeness"]["fraction"] < .70,
                    "big_injections_below_70pct": big is not None and big < .70},
                flipped_first_pass_only=dict(
                    label="Independent first-pass mirrored-flux stress test, not the full CAL pipeline",
                    fixed_dec14=rate(len(fixed), len(peaks)), passed_kic=fixed,
                    curve=[dict(sde_min=x, **rate(sum(passes(p,min_sde=x) for p in peaks),len(peaks)))
                           for x in SDE_THRESHOLDS],
                    receipt_sha256=evidence))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("verified_audit", type=Path)
    p.add_argument("frozen_manifest", type=Path)
    p.add_argument("confirmed_flipped_targets", type=Path)
    p.add_argument("confirmed_flipped_receipts", type=Path)
    a = p.parse_args()
    data = json.loads(a.verified_audit.read_bytes())
    result = summarize(data, a.frozen_manifest, a.confirmed_flipped_targets, a.confirmed_flipped_receipts)
    print(json.dumps(result, indent=2, allow_nan=False))
