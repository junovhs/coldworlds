"""Audit a reflected search and score only a complete, reconciled receipt set."""
import argparse
from collections import defaultdict
import hashlib
import json
from math import isfinite
from pathlib import Path

from scipy.stats import binomtest

from src.transit_consistency import MIN_SDE, consistency, passes

TRANSFORM = "reflect_flattened_flux_about_median"
BANDS = ("30–<100", "100–<300", "300–700", "outside 30–700")
VERSIONS = {"wotan": "2.1.1", "transitleastsquares": "2.3.0", "lightkurve": "2.6.0"}
SETTINGS = {"stop_below_sde": MIN_SDE, "period_days": [30, 1000], "n_transits_min": 2,
            "bin_days": .0208333, "wotan": {"method": "biweight", "window_length": 3.0,
                                           "break_tolerance": .5}, "mask_width": "2x duration"}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def ids(path):
    values = [int(word) for word in path.read_text().split()]
    if len(values) != len(set(values)) or not values or min(values) <= 0:
        raise ValueError(f"Expected unique positive ids: {path.name}")
    return set(values)


def load_records(folder, wanted, *, full, require_all):
    files = {p.name: p for p in folder.glob("*.json") if p.stem.isdecimal()}
    expected = {f"{n}.json" for n in wanted}
    if files.keys() - expected or (require_all and expected - files.keys()):
        raise ValueError("Receipt set differs from its frozen target list")
    records, digests = {}, {}
    iterations = 6 if full else 1
    for name, path in sorted(files.items()):
        n = int(path.stem)
        raw = path.read_bytes()
        d = json.loads(raw)
        p = d["periodic"]
        if (d["archive_id"] != n or d["transform"] != TRANSFORM
                or d.get("search") not in ({"full"} if full else {None, "first_pass"})
                or p["settings"] != SETTINGS | {"iterations": iterations}
                or p["versions"] != VERSIONS
                or not 1 <= len(p["peaks"]) <= iterations):
            raise ValueError(f"Non-frozen search receipt: {name}")
        for i, peak in enumerate(p["peaks"]):
            v = peak["vetting"]["snr_per_transit"]
            if (peak["iteration"] != i or not isfinite(peak["sde"])
                    or not 0 < peak["period_days"] <= 1000 or not isfinite(peak["epoch"])
                    or not isinstance(v, list) or any(s is not None and not isfinite(s) for s in v)
                    or (i < len(p["peaks"])-1 and peak["sde"] < MIN_SDE)):
                raise ValueError(f"Invalid peak sequence: {name}")
        if full and len(p["peaks"]) < iterations and p["peaks"][-1]["sde"] >= MIN_SDE:
            raise ValueError(f"Full search ended before its stopping condition: {name}")
        records[n] = d
        digests[name] = sha(raw)
    return records, digests


def first_peak(d):
    return d["periodic"]["peaks"][0]


def preflight(first_list, first_dir, full_list, full_dir, *, sizes=(320, 256)):
    candidates, wanted = ids(first_list), ids(full_list)
    if (len(candidates), len(wanted)) != sizes or not wanted < candidates:
        raise ValueError("Unexpected size or membership for frozen sets")
    first, first_hash = load_records(first_dir, candidates, full=False, require_all=True)
    routed = {n for n, d in first.items() if first_peak(d)["sde"] >= MIN_SDE}
    if routed != wanted:
        raise ValueError("First-pass rerun routing does not match the frozen full list")
    full, full_hash = load_records(full_dir, wanted, full=True, require_all=False)
    differences = []
    for n, r in sorted(full.items()):
        a, b = first_peak(first[n]), first_peak(r)
        if a != b or first[n]["segments"] != r["segments"] or (
            first[n]["periodic"]["cadences"] != r["periodic"]["cadences"]
        ):
            differences.append({
                "kic": n, "earlier": {x: a[x] for x in ("period_days", "sde")},
                "iteration_one": {x: b[x] for x in ("period_days", "sde")},
                "changes_routing": (a["sde"] >= MIN_SDE) != (b["sde"] >= MIN_SDE),
                "same_segment_count": first[n]["segments"] == r["segments"],
                "same_cadence_count": first[n]["periodic"]["cadences"] == r["periodic"]["cadences"],
                "earlier_sha256": first_hash[f"{n}.json"], "full_sha256": full_hash[f"{n}.json"],
            })
    failures = sorted(p.name for p in full_dir.glob("*.log") if any(
        marker in p.read_text(errors="replace")
        for marker in ("Traceback", "Segmentation fault", "core dumped")
    ))
    report = dict(schema="coldworlds.reflection-scorer-preflight.v1",
                  first_pass_count=len(first), above_threshold=len(routed),
                  stopped_after_one=len(first)-len(routed), full_receipts_available=len(full),
                  missing_full_ids=sorted(wanted-full.keys()), failed_logs=failures,
                  exact_first_peak_replays=len(full)-len(differences),
                  first_peak_differences=differences,
                  first_list_sha256=sha(first_list.read_bytes()), full_list_sha256=sha(full_list.read_bytes()),
                  first_receipt_sha256=first_hash, full_receipt_sha256=full_hash)
    return report, first, full


def band(p):
    return (BANDS[0] if 30 <= p < 100 else BANDS[1] if 100 <= p < 300
            else BANDS[2] if 300 <= p <= 700 else BANDS[3])


def exact(stars, denominator):
    n = len(stars)
    ci = binomtest(n, denominator).proportion_ci(confidence_level=.95, method="exact")
    return {"stars_with_a_pass": n, "stars_searched": denominator, "fraction": n/denominator,
            "exact_95pct_interval": [ci.low, ci.high]}


def score(first_list, first_dir, full_list, full_dir, *, sizes=(320, 256)):
    checked, first, full = preflight(first_list, first_dir, full_list, full_dir, sizes=sizes)
    # Captain ruling (OPS-13, 2026-12-11): the full receipt is what gets scored, so a first-peak difference only
    # matters if it could have changed routing (one side above SDE 12, the other below). Other differences
    # are published in the audit as a reproducibility caveat, not a block.
    if (checked["missing_full_ids"] or checked["failed_logs"]
            or any(d["changes_routing"] for d in checked["first_peak_differences"])):
        raise ValueError("Reflected result not releasable: incomplete, failed, or unreconciled receipts")
    marker = full_dir / "DONE"
    if not marker.is_file() or (full_dir / "HALT.json").exists():
        raise ValueError("No verified completion marker")
    seal = json.loads(marker.read_bytes())
    if (seal.get("worker_exit") != 0 or seal.get("expected_count") != len(full)
            or seal.get("valid_count") != len(full) or seal.get("receipts") != checked["full_receipt_sha256"]
            or seal.get("target_list_sha256") != checked["full_list_sha256"]
            or any(key not in seal or seal[key] for key in ("failed_logs", "missing", "invalid", "unexpected"))):
        raise ValueError("Completion seal does not match the full cohort")
    results, strata = [], defaultdict(set)
    per_band = {b: set() for b in BANDS}
    for kic, row in sorted((first | full).items()):
        for peak in row["periodic"]["peaks"]:
            if not passes(peak):
                continue
            c = consistency(peak)
            b = band(peak["period_days"])
            transits = c["with_data"]
            strata[b, transits].add(kic)
            per_band[b].add(kic)
            results.append(dict(kic=kic, pass_number=peak["iteration"]+1,
                                period_days=peak["period_days"], epoch=peak["epoch"], sde=peak["sde"],
                                transit_snrs=peak["vetting"]["snr_per_transit"], period_band=b, **c))
    return dict(schema="coldworlds.reflection-search-stage-score.v1", calibrated_gate=False,
                scope="DEC-14 search flags before vetting; denominator is all searched stars in each band",
                audit=checked, all_stars=exact({r["kic"] for r in results}, len(first)),
                period_bands={b: exact(per_band[b], len(first)) for b in BANDS},
                nonempty_strata=[dict(period_band=b, transits_with_data=n, **exact(s, len(first)))
                                 for (b, n), s in sorted(strata.items())],
                passing_peaks=results)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["preflight", "score"])
    for arg in ("first_list", "first_dir", "full_list", "full_dir", "output"):
        p.add_argument(arg, type=Path)
    a = p.parse_args()
    inputs = a.first_list, a.first_dir, a.full_list, a.full_dir
    result = preflight(*inputs)[0] if a.mode == "preflight" else score(*inputs)
    with a.output.open("x") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
