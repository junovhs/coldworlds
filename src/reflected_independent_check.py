"""Independently tally all recovered reflected search receipts, before vetting."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path

from scipy.stats import binomtest

from src.reflected_noise_score import preflight, sha


def tally(first, reruns):
    bands = ("30–<100", "100–<300", "300–700", "outside 30–700")
    peaks, periods, strata = [], {b: set() for b in bands}, defaultdict(set)
    for kic in sorted(first):
        for index, p in enumerate((reruns[kic] if kic in reruns else first[kic])["periodic"]["peaks"], 1):
            if p["sde"] < 12:
                continue
            snrs = p["vetting"]["snr_per_transit"]
            values = [x for x in snrs if x is not None and x != 0 and math.isfinite(x)]
            count = len(values)
            if count < 3:
                continue
            threshold = math.hypot(*(max(0, x) for x in values)) / (2 * math.sqrt(count))
            good = sum(x >= threshold for x in values)
            if good < 3 or 4 * good < 3 * count:
                continue
            d = p["period_days"]
            b = bands[0] if 30 <= d < 100 else bands[1] if 100 <= d < 300 else bands[2] if 300 <= d <= 700 else bands[3]
            periods[b].add(kic)
            strata[b, count].add(kic)
            peaks.append(dict(kic=kic, pass_number=index, period_days=d, epoch=p["epoch"], sde=p["sde"],
                              transit_snrs=snrs, period_band=b, with_data=count, good=good,
                              fraction=good / count))

    def rate(stars):
        ci = binomtest(len(stars), len(first)).proportion_ci(method="exact")
        return dict(stars_with_a_pass=len(stars), stars_searched=len(first),
                    fraction=len(stars)/len(first), exact_95pct_interval=[ci.low, ci.high])

    return dict(all_stars=rate({p["kic"] for p in peaks}),
                period_bands={b: rate(s) for b, s in periods.items()},
                nonempty_strata=[dict(period_band=b, transits_with_data=n, **rate(s))
                                 for (b, n), s in sorted(strata.items())],
                passing_peaks=peaks)


def rates_match(actual, reference):
    key = "exact_95pct_interval"
    return ({k: v for k, v in actual.items() if k != key}
            == {k: v for k, v in reference.items() if k != key}
            and len(actual[key]) == len(reference[key]) == 2
            and all(math.isclose(a, b, rel_tol=0, abs_tol=1e-10)
                    for a, b in zip(actual[key], reference[key])))


def audit(root):
    base = root / "docs/reports"
    a, b = base / "READY-01", base / "P1-CAL-NULL"
    full = b / "full256-sealed"
    checked, first, reruns = preflight(a / "flipped-confirm-targets.txt", a / "flipped-confirm",
                                     b / "full256-targets.txt", full)
    marker = (full / "DONE").read_bytes()
    seal = json.loads(marker)
    if ((full / "HALT.json").exists() or checked["failed_logs"] or checked["missing_full_ids"]
            or any(row["changes_routing"] for row in checked["first_peak_differences"])
            or seal["receipts"] != checked["full_receipt_sha256"]
            or seal["target_list_sha256"] != checked["full_list_sha256"]
            or (seal["expected_count"], seal["valid_count"], seal["worker_exit"]) != (256, 256, 0)
            or any(seal[key] for key in ("failed_logs", "missing", "invalid", "unexpected"))):
        raise ValueError("Recorded completion does not verify")
    actual = tally(first, reruns)
    captain_raw = (b / "score.json").read_bytes()
    captain = json.loads(captain_raw)
    bands = actual["period_bands"]
    strata = actual["nonempty_strata"]
    if (actual["passing_peaks"] != captain["passing_peaks"]
            or not rates_match(actual["all_stars"], captain["all_stars"])
            or bands.keys() != captain["period_bands"].keys()
            or not all(rates_match(v, captain["period_bands"][k]) for k, v in bands.items())
            or len(strata) != len(captain["nonempty_strata"])
            or not all(rates_match(a, b) for a, b in zip(strata, captain["nonempty_strata"]))):
        raise ValueError("Independent tally differs from the captain's score")
    peaks = actual["passing_peaks"]
    return dict(schema="coldworlds.reflected-independent-check.v1", **actual,
                seal_sha256=sha(marker), captain_score_sha256=sha(captain_raw),
                full_receipts=len(reruns), first_pass_only=len(first)-len(reruns),
                nonrouting_replay_differences=checked["first_peak_differences"],
                first_pass_passing_stars=len({p["kic"] for p in peaks if p["pass_number"] == 1}),
                near_year_peaks=sum(abs(p["period_days"]/372.53-1) <= .10 for p in peaks),
                scope="Search stage only; no vetting-survival estimate.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    print(json.dumps(audit(parser.parse_args().root), indent=2, allow_nan=False))
