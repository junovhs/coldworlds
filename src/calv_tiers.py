"""VET-22: main-list vs main+low completeness from sealed CAL-V injections (DEC-25 tier).

DEC-25 (Claude Science, VET-21 Q1): a DEC-14-passing peak goes on the main list only if N_good >= 4 transits
with data each carry their share (src.transit_consistency.consistency); N_good = 3 goes to the low list. This
script measures what that tier costs on planted planets, before any vetting veto (the tier is independent of
the vetoes, which are judged separately at fixed planted loss):

  main+low completeness  recovered (a passing peak within 1% of the planted period) / injections with >= 3
                         transits with data, per period bin (same definition as R2 in src.calv_score)
  main completeness      recovered with N_good >= 4 / the same denominator
  low share              recovered on the low list / recovered, overall and in 300-730 d
  expected real moved    planning yield of new host planets (STRATEGY-01 / HOSTS-02: 2-4 in 3,521 hosts)
                         x the low share over 30-730 d. The injections are not drawn from the real period
                         distribution, so this is a planning figure, not a measurement.

Reported for all injections and for MES >= 10 (DEC-18 design sensitivity) when mes.json is given.
Usage: python -m src.calv_tiers <run_dir> <out.json> [--mes mes.json] [--md tiers.md]
"""
import json
import sys
from pathlib import Path

from src.calv_score import wilson
from src.transit_consistency import consistency, passes
from src.vetting_rule import MAIN_MIN_GOOD

P_EDGES = [30, 100, 200, 300, 490, 730.0001]
HOST_YIELD = (2.0, 4.0)        # planning yield of new planets among the 3,521 Kepler planet hosts (HOSTS-02)


def _pbin(p):
    for lo, hi in zip(P_EDGES, P_EDGES[1:]):
        if lo <= p < hi:
            return f"{lo:g}-{min(hi, 730):.0f}"
    return None


def classify(receipt):
    """(period_bin, tier) for one injection receipt: tier is 'main', 'low' or 'missed'; None if not counted."""
    inj = receipt["injection"]
    if receipt.get("status") != "ok" or inj["transits_with_data"] < 3:
        return None
    b = _pbin(inj["period_days"])
    if b is None:
        return None
    hits = [pk for pk in receipt["periodic"]["peaks"]
            if passes(pk) and abs(pk["period_days"] / inj["period_days"] - 1) <= 0.01]
    if not hits:
        return b, "missed", None
    n_good = max(consistency(pk)["good"] for pk in hits)
    return b, ("main" if n_good >= MAIN_MIN_GOOD else "low"), n_good


def _table(items):
    bins = {}
    for b, tier, _ in items:
        c = bins.setdefault(b, {"n": 0, "main": 0, "low": 0})
        c["n"] += 1
        if tier in ("main", "low"):
            c[tier] += 1
    rows = []
    for lo, hi in zip(P_EDGES, P_EDGES[1:]):
        b = f"{lo:g}-{min(hi, 730):.0f}"
        c = bins.get(b, {"n": 0, "main": 0, "low": 0})
        rec = c["main"] + c["low"]
        rows.append({"period_bin": b, "n": c["n"], "main": c["main"], "low": c["low"],
                     "main_completeness": c["main"] / c["n"] if c["n"] else None,
                     "main_wilson95": wilson(c["main"], c["n"]),
                     "main_low_completeness": rec / c["n"] if c["n"] else None,
                     "main_low_wilson95": wilson(rec, c["n"]),
                     "low_share_of_recovered": c["low"] / rec if rec else None})
    rec = [t for t in items if t[1] != "missed"]
    low = [t for t in rec if t[1] == "low"]
    long_rec = [t for t in rec if t[0] in ("300-490", "490-730")]
    long_low = [t for t in long_rec if t[1] == "low"]
    share = len(low) / len(rec) if rec else None
    return {"bins": rows, "injections": len(items), "recovered": len(rec), "low": len(low),
            "low_share": share, "low_share_wilson95": wilson(len(low), len(rec)),
            "low_share_300_730": len(long_low) / len(long_rec) if long_rec else None,
            "low_share_300_730_counts": [len(long_low), len(long_rec)],
            "expected_real_moved_to_low": [HOST_YIELD[0] * share, HOST_YIELD[1] * share] if share is not None else None,
            # upper planning bound: new host planets are mostly long-period (short ones are already catalogued)
            "expected_real_moved_if_all_300_730": ([HOST_YIELD[0] * len(long_low) / len(long_rec),
                                                     HOST_YIELD[1] * len(long_low) / len(long_rec)]
                                                    if long_rec else None)}


def score(run_dir, mes=None):
    items, items_mes = [], []
    for p in sorted((Path(run_dir) / "inject").glob("*.json")):
        r = json.loads(p.read_text())
        c = classify(r)
        if c is None:
            continue
        items.append(c)
        if mes is not None:
            m = mes.get(str(r["archive_id"]))
            if m is not None and m["mes"] >= 10:
                items_mes.append(c)
    out = {"schema": "coldworlds.calv-tiers.v1", "rule": f"main if N_good >= {MAIN_MIN_GOOD} (DEC-25)",
           "vetoes_applied": False, "host_yield_planning": list(HOST_YIELD), "all": _table(items)}
    if mes is not None:
        out["mes_ge_10"] = _table(items_mes)
    return out


def _f(x):
    return "n/a" if x is None else f"{100 * x:.1f}%"


def render_md(s):
    lines = ["# VET-22: main-list tier on CAL-V injections (DEC-25)", "",
             "Generated by `python -m src.calv_tiers` from the sealed CAL-V injection receipts. A recovered "
             "injection (DEC-14-passing peak within 1% of the planted period) goes on the **main list** if "
             f"N_good >= {MAIN_MIN_GOOD} transits carry their share, else on the **low list**. No vetting veto is "
             "applied here; the tier's cost is reported on its own.", ""]
    for key, title in (("all", "All injections with >= 3 transits with data"),
                       ("mes_ge_10", "Injections measuring MES >= 10 (design sensitivity, DEC-18)")):
        t = s.get(key)
        if t is None:
            continue
        lines += [f"## {title}", "", "| Period (d) | Injections | Main | Low | Main completeness (95%) | "
                  "Main+low completeness (95%) | Low share of recovered |", "|---|---|---|---|---|---|---|"]
        for r in t["bins"]:
            mw, lw = r["main_wilson95"], r["main_low_wilson95"]
            lines.append(f"| {r['period_bin']} | {r['n']} | {r['main']} | {r['low']} | {_f(r['main_completeness'])} "
                         f"({_f(mw[0])}-{_f(mw[1])}) | {_f(r['main_low_completeness'])} ({_f(lw[0])}-{_f(lw[1])}) | "
                         f"{_f(r['low_share_of_recovered'])} |")
        k, n = t["low_share_300_730_counts"]
        mv = t["expected_real_moved_to_low"]
        mv2 = t["expected_real_moved_if_all_300_730"]
        lines += ["", f"- Recovered: {t['recovered']} of {t['injections']}; on the low list: {t['low']} "
                  f"({_f(t['low_share'])} of recovered).",
                  f"- 300-730 d: {k} of {n} recovered land on the low list ({_f(t['low_share_300_730'])}).",
                  f"- Expected real new host planets moved to the low list: {mv[0]:.1f}-{mv[1]:.1f} of the planning "
                  "yield of 2-4, weighting periods as the injections were drawn; "
                  f"{mv2[0]:.1f}-{mv2[1]:.1f} if the new planets all sit at 300-730 d, which is closer to the truth "
                  "because short-period host planets are already catalogued. Planning figures, not measurements.",
                  "- Above about 490 d Kepler's 4-year baseline allows at most 3 transits, so no planet there can reach "
                  "the main list: that band is low-list only by construction.", ""]
    return "\n".join(lines) + "\n"


def main(argv):
    run_dir, out = argv[0], argv[1]
    mes = json.loads(Path(argv[argv.index("--mes") + 1]).read_text()) if "--mes" in argv else None
    if isinstance(mes, dict) and "rows" in mes:
        mes = mes["rows"]
    s = score(run_dir, mes)
    Path(out).write_text(json.dumps(s, indent=1) + "\n")
    if "--md" in argv:
        Path(argv[argv.index("--md") + 1]).write_text(render_md(s))
    print(json.dumps({k: s[k]["low_share"] for k in ("all", "mes_ge_10") if k in s}))


if __name__ == "__main__":
    main(sys.argv[1:])
