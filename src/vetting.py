"""First PIPE-02 screen for Kepler; passing it is not Stage 3 vetting."""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from math import isfinite
from pathlib import Path

from src.control_targets import TAP, tap
from src.transit_consistency import passes

# Captain's PIPE-02 bands. Do not screen TESS against Kepler's orbit.
KEPLER_YEAR_DAYS = 372.5
ARTIFACT_FRACTION = 0.03
PERIOD_FRACTION = 0.01
EB_HARMONICS = (1/3, 1/2, 1, 2, 3)
RECURRENCE_FRACTION = 0.01
KEPLER_PHASE_YEAR_DAYS = 372.53
KEPLER_PHASE_ZERO_BKJD = 169.52
KEPLER_PHASE_SPAN_LIMIT = 0.25
KEPLER_NULL_TRANSFORMS = (
    "reflect_flattened_flux_about_median", "season_preserving_year_block_derangement",
)


def kepler_year_diagnostic(peak):
    """Smallest circle arc spanning observed windows, in Kepler-year units."""
    phases = []
    for w in peak["windows"]:
        if w["cadences"] <= 0:
            continue
        if not isfinite(w["epoch"]):
            raise ValueError("Nonfinite observed window epoch")
        phases.append(((w["epoch"] - KEPLER_PHASE_ZERO_BKJD) / KEPLER_PHASE_YEAR_DAYS) % 1)
    phases.sort()
    span = (1 - max(b-a for a, b in zip(phases, phases[1:] + [phases[0]+1]))
            if len(phases) >= 2 else None)
    return {"observed_windows": len(phases), "shortest_phase_arc": span,
            "flagged": len(phases) >= 3 and span is not None and span <= KEPLER_PHASE_SPAN_LIMIT,
            "veto": False}



def screen_kepler(archive_id, peak, catalog_rows):
    """Compare one DEC-14 peak with KOI rows already fetched for this star."""
    period = float(peak["period_days"])
    if not isfinite(period) or period <= 0:
        raise ValueError("Invalid period")
    if not passes(peak):
        raise ValueError("Peak must pass DEC-14 before vetting")
    matches = []
    for row in catalog_rows:
        if int(row["kepid"]) != archive_id:
            raise ValueError("Catalogue row for another target")
        if row["koi_period"] is None:
            continue
        p = float(row["koi_period"])
        if not isfinite(p) or p <= 0:
            continue
        disposition = row["koi_disposition"]
        ratios = EB_HARMONICS if disposition == "FALSE POSITIVE" else (1,)
        for ratio in ratios:
            if abs(period / (p * ratio) - 1) <= PERIOD_FRACTION:
                matches.append({**row, "period_ratio": ratio})
                break
    if matches:
        dispositions = {r["koi_disposition"] for r in matches}
        if "FALSE POSITIVE" in dispositions and len(dispositions) > 1:
            verdict = "catalogue_conflict"
        elif "FALSE POSITIVE" in dispositions:
            verdict = "known_false_positive"
        else:
            verdict = "catalogued_signal"
        return {"outcome": verdict, "stage": "KOI_crossmatch", "matches": matches}
    for alias in (KEPLER_YEAR_DAYS, KEPLER_YEAR_DAYS / 2):
        if abs(period / alias - 1) <= ARTIFACT_FRACTION:
            return {"outcome": "spacecraft_period_veto", "stage": "period_veto",
                    "center_days": alias, "fraction": ARTIFACT_FRACTION}
    return {"outcome": "unvetted", "stage": "initial_screen",
            "pending": ["odd/even and secondary eclipse", "shape and duration", "centroid", "FPP and NFPP"]}


def tls_diagnostics(peak):
    """Carry through TLS's event measurements without interpreting empty windows."""
    v = peak["vetting"]
    windows, depths, snrs = peak["windows"], v["transit_depths"], v["snr_per_transit"]
    if not (len(windows) == len(depths) == len(snrs)):
        raise ValueError("TLS transit diagnostic arrays are not aligned")
    events = []
    for n, (window, depth, snr) in enumerate(zip(windows, depths, snrs), 1):
        if window["cadences"] <= 0 or depth is None:
            continue
        events.append({"window": n, "epoch": window["epoch"], "cadences": window["cadences"],
                       "depth_ppm": round((1 - depth) * 1_000_000, 1), "tls_snr": snr})
    return {"duration_hours": round(24 * peak["duration_days"], 2),
            "tls_odd_even_mismatch": v["odd_even_mismatch"], "events": events,
            "empty_or_unmeasured_windows": len(windows) - len(events)}

def post_mask_matches(peak, peaks):
    """Return later searches that found the same period after masking this peak."""
    period = float(peak["period_days"])
    if not isfinite(period) or period <= 0:
        raise ValueError("Invalid reference period")
    matches = []
    for other in peaks:
        if other["iteration"] <= peak["iteration"]:
            continue
        retry = float(other["period_days"])
        if not isfinite(retry) or retry <= 0:
            raise ValueError("Invalid later-pass period")
        if period * (1 - RECURRENCE_FRACTION) <= retry <= period * (1 + RECURRENCE_FRACTION):
            matches.append({"iteration": other["iteration"], "period_days": retry,
                            "difference_fraction": abs(retry / period - 1),
                            "sde": other.get("sde")})
    return sorted(matches, key=lambda item: item["iteration"])


def run_kepler_screen(paths):
    return run_kepler_screen_records([p.read_bytes() for p in paths])


def run_kepler_screen_records(records, *, transformed_kepler=False, catalogue_rows=None):
    """Screen trusted receipt bytes without unpacking a compressed bundle to disk."""
    targets = [json.loads(data) for data in records]
    if any(not (t.get("mission") == "Kepler" or (
        transformed_kepler and "mission" not in t and t.get("transform") in KEPLER_NULL_TRANSFORMS
    )) for t in targets):
        raise ValueError("This screen supports only Kepler receipts")
    ids = sorted({int(t["archive_id"]) for t in targets})
    if not ids:
        raise ValueError("No receipts")
    query = ("select kepid,kepoi_name,kepler_name,koi_disposition,koi_period,koi_fpflag_ss "
             "from cumulative where kepid in (" + ",".join(map(str, ids)) + ")")
    rows = tap(query) if catalogue_rows is None else catalogue_rows
    if not isinstance(rows, list):
        raise ValueError("Catalogue response is not a row list")
    if any(int(r["kepid"]) not in ids for r in rows):
        raise ValueError("Catalogue returned an unexpected target")
    by_id = {i: [r for r in rows if int(r["kepid"]) == i] for i in ids}
    results = []
    for data, target in zip(records, targets):
        kic = int(target["archive_id"])
        peaks = target["periodic"]["peaks"]
        masked = target["periodic"].get("settings", {}).get("mask_width") == "2x duration"
        recurrence = {}
        if masked:
            for earlier in peaks:
                source = earlier["iteration"]
                for later in post_mask_matches(earlier, peaks):
                    pair = {"masked_iteration": source, "masked_period_days": earlier["period_days"],
                            "later_iteration": later["iteration"], "later_period_days": later["period_days"],
                            "relative_difference": later["difference_fraction"]}
                    recurrence.setdefault(source, []).append(pair)
                    recurrence.setdefault(later["iteration"], []).append(pair)
        for peak in peaks:
            if passes(peak):
                screen = screen_kepler(kic, peak, by_id[kic])
                measured = tls_diagnostics(peak) if screen["outcome"] == "unvetted" else None
                evidence = recurrence.get(peak["iteration"], []) if measured is not None else []
                if evidence:
                    screen["variability_flag"] = {"reason": "period_recurred_after_masking",
                                                  "relative_tolerance": RECURRENCE_FRACTION,
                                                  "matched_pass_pairs": evidence}
                results.append({"kic": kic, "period_days": peak["period_days"],
                                "epoch": peak["epoch"], "sde": peak["sde"],
                                "iteration": peak["iteration"],
                                "input_sha256": hashlib.sha256(data).hexdigest(),
                                "tls_diagnostics": measured,
                                "kepler_year_diagnostic": kepler_year_diagnostic(peak), **screen})
    return {"generated_at": datetime.now(timezone.utc).isoformat(), "tap": TAP,
            "query": query, "catalogue_rows": rows, "screens": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipts", type=Path, nargs="+")
    args = parser.parse_args()
    print(json.dumps(run_kepler_screen(args.receipts), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
