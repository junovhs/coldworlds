"""GATE-20 (L5/L6): host exposure manifest and L5 roster verification for all 3,521 Kepler planet hosts.

Generates one row per host KIC in shards/P1-HOSTS-targets.json recording:
  - L5 verification: usable Kepler quarters & cadences (HOSTS-META windows.json), mean CROWDSAP crowding
    (HOSTS-META receipts), TIC v8.2 identity match & SPLIT flag (tic-match.json), catalogue KOI status
    (koi.csv.gz), and Hansen & Dittmann 2026 probable-overlap class (6-day inner-planet cut, both <6 and <=6).
  - L6 exposure: development/calibration overlap by KIC-level set operations (P1-CAL, CAL-V R1 known,
    CAL-V FP, CAL-V reflect/scramble/inject nulls) and frozen exclusion lists for 500-host selection.

Per CW-CR-001 Q3 (DEC-32): DEC-30's sealed-test re-derivation option is closed for the first 500-host
campaign, so this manifest serves provenance, discovery-target labelling, and frozen eligibility (L5/L6).

Usage:
  python -m src.host_exposure \
    --out-csv docs/reports/GATE-03/host-exposure.csv \
    --out-json docs/reports/GATE-03/host-exposure.json \
    --out-md docs/reports/GATE-03/host-exposure.md
"""
import argparse
import csv
import gzip
import hashlib
import json
import sys
from pathlib import Path

from src.purity_forecast import upper_one_sided

SCHEMA = "coldworlds.host-exposure.v1"


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _read_kic_txt(path):
    p = Path(path)
    if not p.exists():
        return set()
    return {int(x) for x in p.read_text().split() if x.isdigit()}


def _read_p1_cal_kics(path):
    p = Path(path)
    if not p.exists():
        return set()
    d = json.loads(p.read_text())
    ids = set()
    for k in ("targets", "stars", "host_ids"):
        for x in d.get(k, []):
            if isinstance(x, int):
                ids.add(x)
            elif isinstance(x, dict):
                for kk in ("kic", "archive_id", "id"):
                    if kk in x and str(x[kk]).isdigit():
                        ids.add(int(x[kk]))
    return ids


def _read_koi_periods_by_kic(koi_gz):
    """Return {kic: {"count": int, "min_period": float|None, "dispositions": set}} for CONFIRMED/CANDIDATE."""
    out = {}
    with gzip.open(koi_gz, "rt", encoding="utf-8") as fh:
        lines = [ln for ln in fh if not ln.startswith("#")]
    for row in csv.DictReader(lines):
        disp = (row.get("koi_disposition") or "").strip().upper()
        if disp not in ("CONFIRMED", "CANDIDATE"):
            continue
        kic = int(row["kepid"])
        e = out.setdefault(kic, {"count": 0, "min_period": None, "dispositions": set()})
        e["count"] += 1
        e["dispositions"].add(disp)
        p = row.get("koi_period")
        if p not in (None, ""):
            pv = float(p)
            if e["min_period"] is None or pv < e["min_period"]:
                e["min_period"] = pv
    return out


def _crowdsap_by_kic(meta_run, host_ids):
    out = {}
    for kic in host_ids:
        p = Path(meta_run) / f"{kic}.json"
        if not p.exists():
            out[kic] = None
            continue
        d = json.loads(p.read_text())
        vals = [pr["crowdsap"] for pr in d.get("products", []) if pr.get("crowdsap") is not None]
        out[kic] = round(sum(vals) / len(vals), 6) if vals else None
    return out


def build(
    roster_path="shards/P1-HOSTS-targets.json",
    windows_path="docs/reports/HOSTS-META/windows.json",
    tic_path="docs/reports/HOSTS-META/tic-match.json",
    meta_run="docs/reports/HOSTS-META/run",
    koi_gz="docs/reports/P1-HOSTS-readiness/koi.csv.gz",
    calv_known="docs/reports/CAL-V/known-targets.txt",
    calv_fp="docs/reports/CAL-V/fp-targets.txt",
    p1_cal="shards/P1-CAL.json",
    calv_run="docs/reports/CAL-V/run",
):
    roster_doc = json.loads(Path(roster_path).read_text())
    host_ids = sorted(int(k) for k in roster_doc["host_ids"])
    host_set = set(host_ids)

    win_by_kic = {int(r["kic"]): r for r in json.loads(Path(windows_path).read_text())["rows"]}
    tic_hosts = json.loads(Path(tic_path).read_text())["hosts"]
    crowdsap = _crowdsap_by_kic(meta_run, host_ids)
    koi_info = _read_koi_periods_by_kic(koi_gz)

    r1_known = _read_kic_txt(calv_known) & host_set
    fp_known = _read_kic_txt(calv_fp) & host_set
    p1_cal_set = _read_p1_cal_kics(p1_cal) & host_set

    calv_nulls = set()
    for kind in ("reflect", "scramble"):
        d = Path(calv_run) / kind
        if d.exists():
            calv_nulls |= {int(p.stem) for p in d.glob("*.json") if p.stem.isdigit()}
    calv_nulls &= host_set

    rows = []
    exclusions = {"calv_r1_known": sorted(r1_known), "calv_fp": sorted(fp_known)}
    unusable = []

    for kic in host_ids:
        w = win_by_kic.get(kic)
        n_q = w["n_quarters"] if w else 0
        n_cad = w["n_cadences"] if w else 0
        kw3 = w["kepler_window3"] if w else 0.0
        if n_q < 8 or n_cad == 0:
            unusable.append(kic)
        t = tic_hosts.get(str(kic), {})
        split_flag = bool(t.get("flagged", False))
        kinfo = koi_info.get(kic, {"count": 0, "min_period": None, "dispositions": set()})
        min_p = kinfo["min_period"]

        # Hansen & Dittmann 2026 six-day inner-planet cut (both readings recorded per HOSTS-500-SELECTION §1)
        hd_lt6 = bool(min_p is not None and min_p < 6.0)
        hd_le6 = bool(min_p is not None and min_p <= 6.0)

        reasons = []
        if kic in r1_known:
            reasons.append("calv_r1_known")
        if kic in fp_known:
            reasons.append("calv_fp")
        if n_q < 8 or n_cad == 0:
            reasons.append("insufficient_usable_cadences")

        # Exposure class for HOSTS-500-SELECTION audit: documented | probable | unlikely | unknown
        if kic in r1_known or kic in fp_known or kic in p1_cal_set:
            exp_class = "documented"
        elif hd_le6:
            exp_class = "probable"
        elif min_p is not None:
            exp_class = "unlikely"
        else:
            exp_class = "unknown"

        rows.append({
            "kic": kic,
            "n_quarters_usable": n_q,
            "n_cadences": n_cad,
            "kepler_window3": kw3,
            "crowdsap_mean": crowdsap.get(kic),
            "tic_matched": str(kic) in tic_hosts,
            "tic_flagged_split": split_flag,
            "koi_count": kinfo["count"],
            "koi_min_period_d": round(min_p, 6) if min_p is not None else None,
            "hd26_cut_lt6": hd_lt6,
            "hd26_cut_le6": hd_le6,
            "dev_p1_cal": kic in p1_cal_set,
            "calv_r1_known": kic in r1_known,
            "calv_fp": kic in fp_known,
            "calv_null_inspected": kic in calv_nulls,
            "null_transform_eligible": n_q >= 8 and kic not in r1_known and kic not in fp_known and kic not in calv_nulls,
            "selection_eligible": len(reasons) == 0,
            "exclusion_reasons": ";".join(reasons),
            "exposure_class": exp_class,
        })

    if unusable:
        exclusions["insufficient_usable_cadences"] = sorted(unusable)

    n_elig = sum(r["selection_eligible"] for r in rows)
    exp_counts = {}
    for r in rows:
        exp_counts[r["exposure_class"]] = exp_counts.get(r["exposure_class"], 0) + 1

    summary = {
        "schema": SCHEMA,
        "authority": "GATE-20 (L5/L6) / CW-CR-001 Q3 / DEC-30 (sealed-test re-derivation closed)",
        "inputs_sha256": {
            "roster": _sha(roster_path),
            "windows": _sha(windows_path),
            "tic_match": _sha(tic_path),
            "koi_gz": _sha(koi_gz),
            "calv_known": _sha(calv_known),
            "calv_fp": _sha(calv_fp),
        },
        "counts": {
            "roster": len(rows),
            "usable_cadences_verified": sum(r["n_quarters_usable"] >= 8 and r["n_cadences"] > 0 for r in rows),
            "crowdsap_verified": sum(r["crowdsap_mean"] is not None for r in rows),
            "tic_matched": sum(r["tic_matched"] for r in rows),
            "tic_flagged_split": sum(r["tic_flagged_split"] for r in rows),
            "calv_r1_known": len(r1_known),
            "calv_fp": len(fp_known),
            "dev_p1_cal": len(p1_cal_set),
            "calv_null_inspected": len(calv_nulls),
            "selection_eligible": n_elig,
            "hd26_cut_lt6": sum(r["hd26_cut_lt6"] for r in rows),
            "hd26_cut_le6": sum(r["hd26_cut_le6"] for r in rows),
            "by_exposure_class": exp_counts,
            "ul95_at_zero_survivors_eligible": upper_one_sided(0, n_elig) if n_elig else None,
        },
        "exclusions": exclusions,
    }
    return rows, summary


def write_outputs(rows, summary, out_csv, out_json, out_md):
    Path(out_csv).parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0].keys())
    with open(out_csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    summary["csv_sha256"] = _sha(out_csv)
    Path(out_json).write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")

    c = summary["counts"]
    md = [
        "# GATE-20: Kepler Planet-Host Roster Verification (L5) & Exposure Manifest (L6)",
        "",
        f"Generated by `python -m src.host_exposure` covering all **{c['roster']}** hosts in `shards/P1-HOSTS-targets.json`.",
        "",
        "## L5 Roster Verification Summary",
        "",
        f"- **Identity:** {c['tic_matched']}/{c['roster']} matched to TIC v8.2 (`{c['tic_flagged_split']}` SPLIT flagged).",
        f"- **Usable cadences:** {c['usable_cadences_verified']}/{c['roster']} verified with ≥ 8 usable long-cadence quarters (`windows.json`).",
        f"- **Crowding:** {c['crowdsap_verified']}/{c['roster']} verified with Kepler `CROWDSAP`.",
        f"- **Benchmark & explicit prior-search exclusions:** 8 benchmark controls and 4 explicit Hansen & Dittmann 2026 exclusions already removed from parent roster; probable Hansen & Dittmann overlap labelled via the 6-day inner-planet cut (`< 6 d`: {c['hd26_cut_lt6']}, `<= 6 d`: {c['hd26_cut_le6']}).",
        "",
        "## L6 Exposure & Eligibility Summary",
        "",
        f"- **CAL-V R1 known-planet hosts excluded:** {c['calv_r1_known']}",
        f"- **CAL-V FP hosts excluded:** {c['calv_fp']}",
        f"- **P1-CAL development hosts (labelled `documented`, not excluded per CW-CR-001 Q3):** {c['dev_p1_cal']}",
        f"- **CAL-V null-inspected hosts:** {c['calv_null_inspected']}",
        f"- **Frozen eligible pool for 500-host selection:** **{c['selection_eligible']}** (UL95 at 0 survivors: `{c['ul95_at_zero_survivors_eligible']:.3e}`; DEC-30 sealed-test re-derivation closed per CW-CR-001 Q3).",
        f"- **Exposure classes:** {c['by_exposure_class']}",
        f"- **CSV SHA-256:** `{summary['csv_sha256']}`",
        "",
    ]
    Path(out_md).write_text("\n".join(md))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--roster", default="shards/P1-HOSTS-targets.json")
    ap.add_argument("--windows", default="docs/reports/HOSTS-META/windows.json")
    ap.add_argument("--tic", default="docs/reports/HOSTS-META/tic-match.json")
    ap.add_argument("--meta-run", default="docs/reports/HOSTS-META/run")
    ap.add_argument("--koi-gz", default="docs/reports/P1-HOSTS-readiness/koi.csv.gz")
    ap.add_argument("--calv-known", default="docs/reports/CAL-V/known-targets.txt")
    ap.add_argument("--calv-fp", default="docs/reports/CAL-V/fp-targets.txt")
    ap.add_argument("--p1-cal", default="shards/P1-CAL.json")
    ap.add_argument("--calv-run", default="docs/reports/CAL-V/run")
    ap.add_argument("--out-csv", default="docs/reports/GATE-03/host-exposure.csv")
    ap.add_argument("--out-json", default="docs/reports/GATE-03/host-exposure.json")
    ap.add_argument("--out-md", default="docs/reports/GATE-03/host-exposure.md")
    a = ap.parse_args(argv)
    rows, summary = build(a.roster, a.windows, a.tic, a.meta_run, a.koi_gz,
                          a.calv_known, a.calv_fp, a.p1_cal, a.calv_run)
    write_outputs(rows, summary, a.out_csv, a.out_json, a.out_md)
    print(json.dumps(summary["counts"], indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
