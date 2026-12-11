"""Count coverage in the existing planted controls; do not fit or select targets."""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path

from src.control_bench import score_control
from src.vetting_receipt_inventory import alternating_coverage, depth_pair, sha


def audit(root):
    verification_blob = (root / "verification.json").read_bytes()
    seal_blob = (root / "sealed.json").read_bytes()
    bundle = (root / "receipts.jsonl.gz").read_bytes()
    verified, seal = json.loads(verification_blob), json.loads(seal_blob)
    if (verified["sealed"] is not True or sha(seal_blob) != verified["seal_sha256"]
            or sha(bundle) != verified["bundle_sha256"] or sha(bundle) != seal["bundle_sha256"]):
        raise ValueError("Calibration inputs do not match the seal")
    all_rows = {r["kic"]: r for r in verified["receipts"]}
    planted = {k for k, r in all_rows.items() if r["planted"] is True}
    injections = {r["kic"]: r for r in verified["injections"]}
    if (set(injections) != planted or len(planted) != len(verified["injections"])
            or len(planted) != seal["injections"]["n"]):
        raise ValueError("Missing or duplicate planted records")
    values = ("period_days", "radius_earth", "depth_approx")
    keys = [*values, "transits_observed", "recovered_by"]
    if Counter(tuple(r[k] for k in keys) for r in seal["injections"]["results"]) != Counter(
        (*[r["truth"][k] for k in values], r["observed"], r["recovered_by"])
        for r in injections.values()
    ):
        raise ValueError("Injection metadata does not match the sealed results")
    matched, seen = [], set()
    for line in gzip.decompress(bundle).splitlines():
        receipt = json.loads(line)
        k = receipt["archive_id"]
        if k not in planted:
            continue
        original = all_rows[k]
        if k in seen or sha(line) != original["sha256"] or sha(line) != seal["receipts"][f"{k}.json"]:
            raise ValueError(f"Invalid planted search receipt for {k}")
        seen.add(k)
        a = injections[k]
        if a["quarters"] != len(set(original["quarters"])):
            raise ValueError(f"Planted quarter count differs for {k}")
        t = a["truth"]
        score = score_control({"pl_name": f"inj-{k}", "pl_orbper_days": t["period_days"],
                               "pl_tranmid_bjd": t["epoch"] + 2454833.0,
                               "pl_trandur_hr": t["duration_hours"]}, receipt)
        if (score["recovered_by"], score["transits_observed"]) != (a["recovered_by"], a["observed"]):
            raise ValueError(f"Stored recovery did not reproduce for {k}")
        if not score["periodic_match"] or a["quarters"] < 8:
            continue
        it = score["periodic_match"]["iteration"]
        p = next(p for p in receipt["periodic"]["peaks"] if p["iteration"] == it)
        matched.append({"kic": k, "truth_period_days": t["period_days"],
                        "truth_depth_ppm": round(t["depth_approx"] * 1e6, 2),
                        "iteration": it, "search_receipt_sha256": sha(line),
                        "data_windows_by_epoch_parity": alternating_coverage(p),
                        "raw_tls_odd_even_depths": all(depth_pair(p["vetting"].get(name))
                                                      for name in ("depth_mean_even", "depth_mean_odd"))})
    if seen != planted:
        raise ValueError("A planted search receipt is missing")
    long = [r for r in matched if 300 <= r["truth_period_days"] <= 700]
    return {
        "schema": "coldworlds.planted-reference-coverage.v1",
        "bundle_sha256": sha(bundle), "verification_sha256": sha(verification_blob),
        "planted_records_checked": len(seen),
        "periodic_matches_with_eight_quarters": len(matched),
        "long_period_matches": len(long),
        "long_period_one_window_on_either_parity": sum(
            min(r["data_windows_by_epoch_parity"]) == 1 for r in long),
        "long_period_depth_ppm_range": [min(r["truth_depth_ppm"] for r in long),
                                        max(r["truth_depth_ppm"] for r in long)] if long else None,
        "matches": sorted(matched, key=lambda r: r["kic"]),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    args = p.parse_args()
    print(json.dumps(audit(args.root), indent=2, allow_nan=False))
