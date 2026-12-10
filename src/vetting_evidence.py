"""Offline provenance audit of Kepler diagnostic products, not a new vetting method."""
import argparse
from collections import Counter
import json
from pathlib import Path

from src.vetting_cal import sha, verified_inputs

PIPE = "docs/reports/PIPE-02"
CAL = "docs/reports/P1-CAL"
DIFFERENCE = "docs/reports/P1-CAL-vetting/pixel-differences/difference.json"


def attach(row, source_hash, peaks, *, kind, source, ephemeris_field=None):
    key = row["kic"], row["iteration"]
    peak = peaks.get(key)
    period_match = peak is not None and row["period_days"] == peak["period_days"]
    epoch_match = ephemeris_field is None or (
        peak is not None and row[ephemeris_field] == peak["epoch"]
    )
    if not period_match or not epoch_match:
        state = "different_peak"
    elif row["receipt_sha256"] != peak["input_sha256"]:
        state = "different_search_receipt"
    else:
        state = "sealed_diagnostic_only"
    return {
        "kind": kind, "kic": key[0], "iteration": key[1], "state": state,
        "source": source, "source_sha256": source_hash,
        "recorded_parent_sha256": row["receipt_sha256"],
        "expected_parent_sha256": None if peak is None else peak["input_sha256"],
        "calibrated_stage3_evidence": False,
    }


def attach_fpp(row, source_hash, folds, *, source):
    # The saved experiments name an exact fold byte hash, not just a star.
    fold = folds.get(row["fold_sha256"])
    if fold is None or fold["kic"] != row["kic"]:
        state = "missing_or_mismatched_fold"
        iteration = None
    else:
        state = fold["state"]
        iteration = fold["iteration"]
    return {
        "kind": "triceratops_smoke", "kic": row["kic"], "iteration": iteration,
        "state": state, "source": source, "source_sha256": source_hash,
        "recorded_fold_sha256": row["fold_sha256"],
        "producer_status": row["status"], "calibrated_stage3_evidence": False,
    }


def audit(root, observed_at):
    def data(path):
        raw = (root / path).read_bytes()
        return json.loads(raw), sha(raw)

    pool, pool_hash = data(f"{CAL}/vetting-pool.json")
    seal, _ = data(f"{CAL}/sealed.json")
    lines, expected = verified_inputs(pool, seal, (root / CAL / "receipts.jsonl.gz").read_bytes())
    epochs = {}
    for line in lines:
        receipt = json.loads(line)
        for p in receipt["periodic"]["peaks"]:
            key = receipt["archive_id"], p["iteration"]
            if key in expected:
                if key in epochs:
                    raise ValueError("Duplicate sealed peak")
                epochs[key] = p["epoch"]
    cards = {kic: None for kic, _ in expected}
    peaks = {}
    for kic in sorted(cards):
        card, digest = data(f"{PIPE}/recurrence/{kic}.json")
        if card["kic"] != kic or card["stage3_pass"] is not False:
            raise ValueError(f"Unexpected card identity or Stage 3 disposition: {kic}")
        cards[kic] = digest
        for p in card["peaks"]:
            key = p["kic"], p["iteration"]
            if (key[0] != kic or key in peaks or key not in expected
                    or (p["period_days"], p["input_sha256"]) != expected[key]
                    or p["epoch"] != epochs[key] or p["stage3_pass"] is not False):
                raise ValueError(f"Card peak does not match the sealed pool: {key}")
            peaks[key] = p
    if set(peaks) != set(expected):
        raise ValueError("Cards do not cover the complete sealed pool")

    evidence, folds = [], {}
    for kic in (4813563, 12734905, 3117123, 8331644):
        source = f"{PIPE}/folds/{kic}.json"
        row, digest = data(source)
        item = attach(row, digest, peaks, kind="fold", source=source, ephemeris_field="epoch_bkjd")
        folds[digest] = item
        evidence.append(item)
    for source, kind, unwrap in (
        (f"{PIPE}/fixed-ephemeris.json", "fixed_ephemeris", lambda d: d["targets"]),
        (f"{PIPE}/centroid-moments.json", "centroid_moments", lambda d: d),
        (DIFFERENCE, "difference_image", lambda d: [d]),
    ):
        rows, digest = data(source)
        for row in unwrap(rows):
            evidence.append(attach(row, digest, peaks, kind=kind, source=source,
                                   ephemeris_field="epoch_bkjd" if kind == "fixed_ephemeris" else None))
    for name in ("known-fpp-first", "known-fpp-checked"):
        source = f"{PIPE}/folds/{name}.json"
        row, digest = data(source)
        evidence.append(attach_fpp(row, digest, folds, source=source))
    buckets = {
        key: dict(sorted(Counter(e["state"] for e in evidence if e["kind"] == key).items()))
        for key in sorted({e["kind"] for e in evidence})
    }
    return {
        "schema": "coldworlds.stage3-provenance-audit.v1", "observed_at": observed_at,
        "input_pool_sha256": pool_hash, "bundle_sha256": seal["bundle_sha256"],
        "card_sha256": {str(k): v for k, v in cards.items()}, "cards_checked": len(cards),
        "peaks_checked": len(peaks), "diagnostics_checked": len(evidence),
        "diagnostic_linkage": buckets, "calibrated_diagnostics": 0,
        "stage3_passes": 0, "diagnostics": evidence,
        "peaks": [
            {"kic": kic, "iteration": it, "outcome": peak["outcome"],
             "stage3": peak["stage3"], "stage3_pass": False,
             "sealed_diagnostic_kinds": sorted({
                 e["kind"] for e in evidence if (e["kic"], e["iteration"]) == (kic, it)
                 and e["state"] == "sealed_diagnostic_only"
             })}
            for (kic, it), peak in sorted(peaks.items())
        ],
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path("."))
    p.add_argument("--observed-at", required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    a.output.write_text(json.dumps(audit(a.root, a.observed_at), indent=2, allow_nan=False) + "\n")
