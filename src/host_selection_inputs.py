"""HOSTS-08 (L7): assemble the hashed metadata table for 500-host selection v1 and render the mandatory audit.

Reads only frozen, pre-existing metadata artifacts (no flux, no search outputs):
  - shards/P1-HOSTS-targets.json (parent roster, 3,521 hosts)
  - docs/reports/GATE-03/host-exposure.json & .csv (L5/L6 exclusions, multiplicity, exposure_class, detector_history)
  - docs/reports/HOSTS-META/dr25-stellar-hosts.csv (kepmag, radius, rrmscdpp12p0)
  - docs/reports/HOSTS-META/windows.json (kepler_window3 and 300-450 / 450-600 / 600-730 sub-bands)
  - docs/reports/HOSTS-META/tess-followup.json (conditional TESS follow-up probability)

Usage:
  python -m src.host_selection_inputs build docs/reports/HOSTS-500/selection-inputs.json
  python -m src.host_selection_inputs render docs/reports/HOSTS-500/selection-frozen.json docs/reports/HOSTS-500/audit.md
"""
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

SCHEMA = "coldworlds.host-selection-inputs.v1"


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _flt(val):
    if val is None or str(val).strip() == "":
        return None
    return float(val)


def build_inputs(
    roster_path="shards/P1-HOSTS-targets.json",
    exposure_json="docs/reports/GATE-03/host-exposure.json",
    exposure_csv="docs/reports/GATE-03/host-exposure.csv",
    dr25_csv="docs/reports/HOSTS-META/dr25-stellar-hosts.csv",
    windows_json="docs/reports/HOSTS-META/windows.json",
    tess_json="docs/reports/HOSTS-META/tess-followup.json",
):
    parent_ids = sorted(int(k) for k in json.loads(Path(roster_path).read_text())["host_ids"])
    exp_doc = json.loads(Path(exposure_json).read_text())
    exclusions = exp_doc["exclusions"]

    exp_rows = {}
    with open(exposure_csv, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            exp_rows[int(r["kic"])] = r

    dr25 = {}
    with open(dr25_csv, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            dr25[int(r["kepid"])] = r

    win = {int(r["kic"]): r for r in json.loads(Path(windows_json).read_text())["rows"]}
    tess = {int(r["kic"]): r for r in json.loads(Path(tess_json).read_text())["rows"]}

    features = {}
    for kic in parent_ids:
        er = exp_rows[kic]
        dr = dr25.get(kic, {})
        wr = win[kic]
        tr = tess[kic]
        if er["calv_r1_known"] == "True":
            det_hist = "calv_r1_known"
        elif er["calv_fp"] == "True":
            det_hist = "calv_fp"
        elif er["dev_p1_cal"] == "True":
            det_hist = "p1_cal"
        else:
            det_hist = "none"
        features[str(kic)] = {
            "multiplicity": int(er["koi_count"]),
            "cdpp_long_ppm": _flt(dr.get("rrmscdpp12p0")),
            "kepler_window3": float(wr["kepler_window3"]),
            "window_300_450": float(wr["window_300_450"]),
            "window_450_600": float(wr["window_450_600"]),
            "window_600_730": float(wr["window_600_730"]),
            "tess_followup": tr["tess_followup"],
            "kepmag": _flt(dr.get("kepmag")),
            "radius": _flt(dr.get("radius")),
            "exposure_class": er["exposure_class"],
            "detector_history": det_hist,
        }

    return {
        "schema": SCHEMA,
        "inputs_sha256": {
            "roster": _sha(roster_path),
            "exposure_json": _sha(exposure_json),
            "exposure_csv": _sha(exposure_csv),
            "dr25_csv": _sha(dr25_csv),
            "windows_json": _sha(windows_json),
            "tess_followup_json": _sha(tess_json),
        },
        "parent_ids": parent_ids,
        "exclusions": exclusions,
        "features": features,
    }


def render_audit(sel):
    c = sel["counts"]
    au = sel["audit"]
    L = [
        "# 500-Host Selection v1 — Frozen Roster, Blocks, and Mandatory Audit (L7)",
        "",
        f"- **Schema:** `{sel['schema']}`",
        f"- **Committed seed:** `{sel['seed']}` (unchanged from v0/v1, CW-CR-002 / DEC-33)",
        f"- **Inputs SHA-256:** `{sel.get('inputs_sha256', '')}`",
        f"- **Counts:** parent = **{c['parent']}**, rejected = **{c['rejected']}**, eligible = **{c['eligible']}**, ranked arm = **{c['ranked']}**, random arm = **{c['random']}**, shortfall = `{c['shortfall']}`.",
        "",
        "## 1. Production Block Order",
        "",
        "| Block | Ranked | Random | Total |",
        "|---:|---:|---:|---:|",
    ]
    for b in sel["blocks"]:
        L.append(f"| {b['block']} | {b['ranked']} | {b['random']} | {len(b['order'])} |")

    L += [
        "",
        "## 2. Concentration Diagnostic (Tie-Aware)",
        "",
        f"Independent 400-star overlap reference: `{au['independent_overlap_reference']:.4f}`.",
        "",
        "| Component | Seeded overlap | Expected | Min | Max | Boundary tie | Level (on max) |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    for comp, v in au["concentration"].items():
        L.append(f"| `{comp}` | {v['seeded']:.3f} | {v['expected']:.3f} | {v['min']:.3f} | {v['max']:.3f} | {v['boundary_tie']} | **{v['level']}** |")

    L += [
        "",
        "## 3. Leave-One-Component-Out & Joint Brightness Check",
        "",
        "| Removed component | Fraction replaced | Flagged (> 0.40) |",
        "|---|---:|---|",
    ]
    for comp, v in au["leave_one_out"].items():
        L.append(f"| `{comp}` | {v['replaced']:.3f} | `{v['flag']}` |")
    L += [
        "",
        f"- **Joint CDPP + TESS overlap with ranked arm:** `{au['joint_cdpp_tess_overlap']:.3f}`",
        f"- **Spearman rank correlations:** {au['spearman']}",
        "",
        "## 4. Missingness & Review Triggers",
        "",
        f"- **Review triggers:** {au['missingness']['review_triggers'] or 'none'}",
    ]
    for grp in ("eligible", "ranking_pool", "ranked", "random"):
        L.append(f"- `{grp}` rates: {au['missingness'][grp]['rates']}")

    L += ["", "## 5. Category Enrichment (Ranked Arm vs Ranking Pool)", ""]
    for col, tbl in au["enrichment"].items():
        L.append(f"### `{col}`")
        L.append("| Category | Pool count | Ranked count | Enrichment ratio |")
        L.append("|---|---:|---:|---:|")
        for cat, v in tbl.items():
            er = "n/a" if v["enrichment"] is None else f"{v['enrichment']:.2f}x"
            L.append(f"| `{cat}` | {v['pool']} | {v['ranked']} | {er} |")
        L.append("")

    L += ["## 6. Descriptive Quantiles (p10 / p50 / p90)", ""]
    for grp in ("eligible", "ranked", "random"):
        L.append(f"### Group: `{grp}`")
        L.append("| Metric | n | missing | p10 | p50 | p90 |")
        L.append("|---|---:|---:|---:|---:|---:|")
        for col, v in au["describe"][grp]["numeric"].items():
            if v["n"] == 0:
                L.append(f"| `{col}` | 0 | {v['missing']} | — | — | — |")
            else:
                L.append(f"| `{col}` | {v['n']} | {v['missing']} | {v['p10']:.4g} | {v['p50']:.4g} | {v['p90']:.4g} |")
        L.append("")
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("out")
    r = sub.add_parser("render")
    r.add_argument("selection_json")
    r.add_argument("out_md")
    a = ap.parse_args(argv)
    if a.cmd == "build":
        doc = build_inputs()
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(doc, sort_keys=True, separators=(",", ":")) + "\n")
        print(json.dumps({"parent": len(doc["parent_ids"]),
                          "exclusions": {k: len(v) for k, v in doc["exclusions"].items()},
                          "sha256": _sha(a.out)}, indent=1))
    else:
        sel = json.loads(Path(a.selection_json).read_text())
        Path(a.out_md).write_text(render_audit(sel))
        print(json.dumps({"written": a.out_md,
                          "missingness_triggers": sel["audit"]["missingness"]["review_triggers"],
                          "concentration_levels": {k: v["level"] for k, v in sel["audit"]["concentration"].items()}},
                         indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
