"""Generate auditable Kepler vetting cards; unresolved evidence never passes Stage 3."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path

from src.vetting_cal import audit


def screen_disposition(result, reference=None):
    """Separate known-control validation from new-source selection."""
    outcome = result["outcome"]
    stage3 = "not_applicable"
    gaia = []
    if outcome == "catalogued_signal" and reference:
        matched = any(m["kepoi_name"] == reference["koi"] and
                      m["koi_disposition"] == "CONFIRMED" for m in result["matches"])
        sources = reference["gaia_dr4_rows"]
        if matched:
            if not sources or any(not str(s["source_id"]).isdigit() or
                                  not math.isfinite(float(s["sep_arcsec"])) or
                                  not 0 <= float(s["sep_arcsec"]) <= 3 for s in sources):
                raise ValueError("Control is missing a valid Gaia DR4 cone receipt")
            outcome, gaia = "known_control_pass", sources
    if outcome == "unvetted":
        stage3 = "pending"
    pending = ["calibrated odd/even and secondary eclipse assessment",
               "shape and duration versus stellar density",
               "calibrated centroid localization", "reliable FPP and NFPP"] if stage3 == "pending" else []
    return {**result, "outcome": outcome, "stage3": stage3, "stage3_pass": False,
            "gaia_dr4_rows": gaia, "pending": pending}


def build_cards(calibration, control_reference, ready_ids, known_false_positive):
    """Use one card per target; overlapping CAL and READY labels are not extra stars."""
    reference_id = int(control_reference["archive_match"]["kepid"])
    reference = {"koi": control_reference["archive_match"]["kepoi_name"],
                 "gaia_dr4_rows": control_reference["gaia_dr4_rows"]}
    grouped = defaultdict(list)
    for peak in calibration["screens"]:
        kic = peak["kic"]
        grouped[kic].append(screen_disposition(peak, reference if kic == reference_id else None))
    if len(grouped) != calibration["star_count"] or not set(ready_ids).issubset(grouped):
        raise ValueError("Not all named targets are represented in the sealed audit")
    if not any(p["outcome"] == "known_control_pass" for p in grouped[reference_id]):
        raise ValueError("Known planet did not pass the reference check")
    if not any(p["outcome"] == "known_false_positive" and p["stage"] == "KOI_crossmatch"
               and p["iteration"] == 0
               and any(m["kepoi_name"] == "K07303.01" and m["period_ratio"] == 3
                       for m in p["matches"])
               for p in grouped[known_false_positive]):
        raise ValueError("The false-positive control did not fail at KOI matching")
    cards = []
    for kic, peaks in sorted(grouped.items()):
        labels = ["P1-CAL"]
        if kic in ready_ids:
            labels.append("READY-01")
        if kic in (reference_id, known_false_positive):
            labels.append("test_control")
        cards.append({"kic": kic, "inputs": labels, "stage3_pass": False, "peaks": peaks})
    return cards


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("calibration_dir", type=Path)
    parser.add_argument("control_receipt", type=Path)
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    paths = ["vetting-pool.json", "sealed.json", "receipts.jsonl.gz"]
    calibration = audit(*(args.calibration_dir.joinpath(p).read_bytes() for p in paths))
    reference = args.control_receipt.read_bytes()
    ready = (12734905, 3117123, 8331644)
    cards = build_cards(calibration, json.loads(reference)["known_control"], ready, 10274244)
    args.output_dir.mkdir(parents=True, exist_ok=False)
    for card in cards:
        (args.output_dir / f"{card['kic']}.json").write_text(json.dumps(card, indent=2, allow_nan=False)+"\n")
    summary = {k: v for k, v in calibration.items() if k != "screens" and k != "counts_by_peak"}
    summary.update(card_count=len(cards), ready_overlap=list(ready),
                   control_receipt_sha256=hashlib.sha256(reference).hexdigest(),
                   counts_by_peak=dict(Counter(p["outcome"] for c in cards for p in c["peaks"])),
                   variability_flagged_peaks=sum("variability_flag" in p for c in cards for p in c["peaks"]),
                   variability_flagged_stars=sum(any("variability_flag" in p for p in c["peaks"]) for c in cards),
                   stage3_passes=0)
    (args.output_dir / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
