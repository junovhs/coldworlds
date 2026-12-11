"""Inventory raw vetting inputs in sealed receipts; never issue a verdict."""
import argparse
import json
import math
from pathlib import Path

from src.vetting_cal import sha, verified_inputs

CAL = Path("docs/reports/P1-CAL")
CARDS = Path("docs/reports/PIPE-02/recurrence")


def finite(x):
    return type(x) in (int, float) and math.isfinite(x)


def positive(x):
    return finite(x) and x > 0


def depth_pair(value):
    return (isinstance(value, list) and len(value) == 2
            and finite(value[0]) and positive(value[1]))


def alternating_coverage(peak):
    """Count predicted windows with any cadences, not independent detections."""
    period, epoch = peak["period_days"], peak["epoch"]
    if not positive(period) or not finite(epoch):
        raise ValueError("Invalid ephemeris")
    seen, counts = set(), [0, 0]
    for w in peak["windows"]:
        if not finite(w["epoch"]) or type(w["cadences"]) is not int or w["cadences"] < 0:
            raise ValueError("Invalid window")
        time = w["epoch"]
        number = round((time - epoch) / period)
        if number in seen or not math.isclose(time, epoch + number * period, rel_tol=0, abs_tol=1e-7):
            raise ValueError("Duplicate or off-ephemeris window")
        seen.add(number)
        if w["cadences"]:
            counts[number % 2] += 1
    return counts


def inventory(root):
    cal = root / CAL
    pool_raw = (cal / "vetting-pool.json").read_bytes()
    seal = json.loads((cal / "sealed.json").read_bytes())
    lines, expected = verified_inputs(
        json.loads(pool_raw), seal, (cal / "receipts.jsonl.gz").read_bytes()
    )
    raw = {}
    for line in lines:
        receipt = json.loads(line)
        for p in receipt["periodic"]["peaks"]:
            key = receipt["archive_id"], p["iteration"]
            if key in expected:
                if key in raw:
                    raise ValueError(f"Duplicate receipt peak: {key}")
                raw[key] = p

    rows, seen, card_hashes = [], set(), {}
    for kic in sorted({kic for kic, _ in expected}):
        card_bytes = (root / CARDS / f"{kic}.json").read_bytes()
        card = json.loads(card_bytes)
        if card["kic"] != kic or card["stage3_pass"] is not False:
            raise ValueError(f"Unexpected card identity or verdict: {kic}")
        card_hashes[str(kic)] = sha(card_bytes)
        for p in card["peaks"]:
            key = p["kic"], p["iteration"]
            if (key[0] != kic or key in seen or key not in raw
                    or (p["period_days"], p["input_sha256"]) != expected[key]
                    or p["epoch"] != raw[key]["epoch"] or p["stage3_pass"] is not False):
                raise ValueError(f"Card peak does not match the sealed pool: {key}")
            seen.add(key)
            if p["outcome"] != "unvetted" or "variability_flag" in p:
                continue
            peak = raw[key]
            fields = peak["vetting"]
            rows.append({
                "kic": kic, "iteration": key[1],
                "period_days": peak["period_days"],
                "data_windows_by_epoch_parity": alternating_coverage(peak),
                "tls_duration_hours": 24 * peak["duration_days"] if positive(peak.get("duration_days")) else None,
                "has_tls_odd_even_depths": all(depth_pair(fields.get(k))
                                               for k in ("depth_mean_odd", "depth_mean_even")),
                "has_tls_duration_and_radius_ratio": (
                    positive(peak.get("duration_days")) and positive(fields.get("rp_rs"))),
            })
    if seen != set(expected):
        raise ValueError("Cards do not cover the complete sealed pool")
    return {
        "schema": "coldworlds.stage3-receipt-inventory.v2",
        "pool_sha256": sha(pool_raw), "bundle_sha256": seal["bundle_sha256"],
        "card_sha256": card_hashes, "peaks_checked": len(seen),
        "unflagged_unresolved_peaks": len(rows),
        "raw_tls_odd_even_depths": sum(r["has_tls_odd_even_depths"] for r in rows),
        "raw_tls_duration_and_radius_ratio": sum(r["has_tls_duration_and_radius_ratio"] for r in rows),
        "not_measured_by_this_audit": [
            "calibrated odd/even or secondary eclipse",
            "shape versus stellar density", "centroid localization", "calibrated FPP and NFPP",
        ],
        "peaks": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    args = parser.parse_args()
    print(json.dumps(inventory(args.root), indent=2, allow_nan=False))
