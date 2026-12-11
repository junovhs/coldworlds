"""Run available PIPE-02 stages on sealed CAL-10 null peaks, without assigning Stage 3 passes."""
import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path

from src.reflected_noise_score import BANDS, SETTINGS, VERSIONS, band, ids, score, sha
from src.transit_consistency import consistency, passes
from src.vetting import KEPLER_NULL_TRANSFORMS, kepler_year_diagnostic, run_kepler_screen_records
from src.vetting_injection_coverage import audit as audit_injections
from src.vetting_pipeline import screen_disposition


def load_scrambled(directory, target_path):
    seal_path = directory / "DONE"
    seal = json.loads(seal_path.read_bytes())
    wanted = ids(target_path)
    expected = {f"{k}.json" for k in wanted}
    if (len(wanted) != 32 or (directory / "HALT.json").exists()
            or seal["worker_exit"] != 0 or seal["expected_count"] != 32 or seal["valid_count"] != 32
            or seal["target_list_sha256"] != sha(target_path.read_bytes())
            or any(seal[k] for k in ("missing", "invalid", "unexpected", "failed_logs"))
            or set(seal["receipts"]) != expected
            or {p.name for p in directory.glob("*.json")} != expected):
        raise ValueError("Scrambled pilot is incomplete or unsealed")
    rows = {}
    for k in sorted(wanted):
        name = f"{k}.json"
        raw = (directory / name).read_bytes()
        obj = json.loads(raw)
        peaks = obj["periodic"]["peaks"]
        if (sha(raw) != seal["receipts"][name] or obj["archive_id"] != k
                or obj["search"] != "full" or obj["transform"] != KEPLER_NULL_TRANSFORMS[1]
                or obj["periodic"]["settings"] != SETTINGS | {"iterations": 6}
                or obj["periodic"]["versions"] != VERSIONS
                or not 1 <= len(peaks) <= 6
                or [p["iteration"] for p in peaks] != list(range(len(peaks)))):
            raise ValueError(f"Scrambled receipt does not describe a sealed run: {name}")
        rows[k] = raw
    return rows, sha(seal_path.read_bytes())


def report_summary(rows):
    strata = defaultdict(Counter)
    for p in rows:
        strata[(p["null"], p["period_band"], p["with_data"])]["search_flags"] += 1
        strata[(p["null"], p["period_band"], p["with_data"])][p["disposition"]] += 1
    labels = ("search_flags", "initially_screened_out", "pending_recurrence",
              "pending_no_recurrence", "stage3_cleared")
    return [{"null": mode, "period_band": b, "transit_count": n,
             **{k: c[k] for k in labels}} for (mode, b, n), c in sorted(strata.items())]


def audit(repo, stored=None):
    base = repo / "docs/reports/P1-CAL-NULL"
    ready = repo / "docs/reports/READY-01"
    full = base / "full256-sealed"
    reflected = score(ready / "flipped-confirm-targets.txt", ready / "flipped-confirm",
                      base / "full256-targets.txt", full)
    target_rows = {mode: {} for mode in ("reflect", "scramble")}
    for p in reflected["passing_peaks"]:
        k = p["kic"]
        data = (full / f"{k}.json").read_bytes()
        if sha(data) != reflected["audit"]["full_receipt_sha256"][f"{k}.json"]:
            raise ValueError("Reflected receipt changed during read")
        target_rows["reflect"][k] = data
    scrambled, scramble_digest = load_scrambled(base / "scramble32", base / "scramble32-targets.txt")
    target_rows["scramble"] = {k: data for k, data in scrambled.items()
                               if any(map(passes, json.loads(data)["periodic"]["peaks"]))}
    if set(target_rows["reflect"]) & set(target_rows["scramble"]):
        raise ValueError("Reflected and scrambled targets overlap")
    all_inputs = {**target_rows["reflect"], **target_rows["scramble"]}
    res = run_kepler_screen_records(list(all_inputs.values()), transformed_kepler=True,
                                    catalogue_rows=stored)
    modes = {k: mode for mode, targets in target_rows.items() for k in targets}
    peaks = {(k, p["iteration"]): p for k, data in all_inputs.items()
             for p in json.loads(data)["periodic"]["peaks"] if passes(p)}
    expected_reflected = {(p["kic"], p["pass_number"]-1) for p in reflected["passing_peaks"]}
    if {key for key in peaks if modes[key[0]] == "reflect"} != expected_reflected:
        raise ValueError("Reflected passing peaks differ from the scored identities")
    rows = []
    for s in res["screens"]:
        k = s["kic"]
        ref = peaks.pop((k, s["iteration"]))
        p = screen_disposition(s)
        disposition = ("stage3_cleared" if p["stage3_pass"] else
                       "initially_screened_out" if p["outcome"] != "unvetted" else
                       "pending_recurrence" if "variability_flag" in p else "pending_no_recurrence")
        rows.append({"null": modes[k], "period_band": band(p["period_days"]),
                     "with_data": consistency(ref)["with_data"], "disposition": disposition, **p})
    if peaks or Counter(r["null"] for r in rows) != {"reflect": 26, "scramble": 3}:
        raise ValueError("PIPE-02 did not emit all 29 expected DEC-14 passing peaks")
    injections_dir = repo / "docs/reports/P1-CAL"
    inj = audit_injections(injections_dir)
    matched = {p["kic"]: p for p in inj["matches"]}
    reference = []
    bundle = (injections_dir / "receipts.jsonl.gz").read_bytes()
    if sha(bundle) != inj["bundle_sha256"]:
        raise ValueError("Injection bundle changed during read")
    for line in gzip.decompress(bundle).splitlines():
        rec = json.loads(line)
        m = matched.get(rec["archive_id"])
        if m is not None:
            if sha(line) != m["search_receipt_sha256"]:
                raise ValueError("Injection source search digest mismatch")
            p = next(x for x in rec["periodic"]["peaks"] if x["iteration"] == m["iteration"])
            reference.append({**m, "period_band": band(m["truth_period_days"]),
                              "kepler_year_diagnostic": kepler_year_diagnostic(p)})
    return {
        "schema": "coldworlds.null-vetting.v1",
        "scope": "Available PIPE-02 stages; no post-vetting rate or veto introduced",
        "null_star_denominators": {"reflect": 320, "scramble": 32},
        "reflected_seal_sha256": sha((full / "DONE").read_bytes()),
        "scramble_seal_sha256": scramble_digest,
        "injection_cohort": {**{k: v for k, v in inj.items() if k != "matches"},
                             "hypothetically_lost_periodic": sum(
                                 p["kepler_year_diagnostic"]["flagged"] for p in reference),
                             "reference": reference},
        "bands": list(BANDS), "by_band_transit_count": report_summary(rows),
        "catalogue": {k: v for k, v in res.items() if k != "screens"},
        "rows": rows,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("repo", type=Path)
    p.add_argument("--catalogue-snapshot", type=Path, help="Replay against the saved NASA TAP rows")
    args = p.parse_args()
    stored = None if args.catalogue_snapshot is None else json.loads(
        args.catalogue_snapshot.read_bytes())["catalogue"]["catalogue_rows"]
    print(json.dumps(audit(args.repo, stored=stored), indent=2, allow_nan=False))
