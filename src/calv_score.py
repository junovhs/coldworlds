"""CAL-14: search-stage numbers from a sealed CAL-V run (before any vetting).

R1 known planets: each confirmed KOI (30-730 d) on a searched host counts as recovered if a DEC-14-passing
   peak matches its period within 1%; Wilson 95% bounds.
R2 completeness: injections with >= 3 transits with data, recovered = a DEC-14-passing peak within 1% of the
   planted period (and epoch within 0.1 d, reported separately), by target-SNR bin and period bin.
R3 nulls: stars with >= 1 passing peak, per null kind, by period band (search stage only).
R5 false positives: false-positive KOIs reaching DEC-14 (search stage only; vetting must reject them).
R7 cost: wall seconds per job (median, 95th percentile) by kind; skip and failure counts.
R2 by MES (DEC-18): with --mes <mes.json> (src.calv_mes) the same recoveries are also binned by duration-scale
   SNR; injections without an MES row are counted, never dropped silently.
Usage: python -m src.calv_score <run_dir> <koi_csv> <out.json> [--mes mes.json] [--md index.md]
"""
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

from src.transit_consistency import passes
from src.vetting_tune import koi_periods

SNR_BINS = [5, 7, 10, 15, 20, 30.0001]
MES_BINS = [-1e9, 7, 10, 12, 15, 20, 1e9]   # MES can be negative when noise swamps the planted dip
P_BINS = [30, 100, 300, 730.0001]


def wilson(k, n, z=1.96):
    if n == 0:
        return [None, None]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [c - h, c + h]


def _bin(x, edges):
    for i in range(len(edges) - 1):
        if edges[i] <= x < edges[i + 1]:
            lo = "<" if edges[i] <= -1e8 else f"{edges[i]:g}-"
            hi = "+" if edges[i + 1] >= 1e8 else f"{edges[i + 1]:.0f}"
            return f"<{hi}" if lo == "<" else (f"{edges[i]:g}+" if hi == "+" else f"{lo}{hi}")
    return None


def score(run_dir, koi_csv, mes=None):
    run_dir = Path(run_dir)
    kois = koi_periods(koi_csv)
    walls, status = defaultdict(list), defaultdict(lambda: defaultdict(int))
    nulls = defaultdict(lambda: {"stars": 0, "with_pass": 0, "bands": defaultdict(int)})
    comp = defaultdict(lambda: [0, 0, 0])            # recovered, recovered with epoch ok, total
    comp_mes, no_mes = defaultdict(lambda: [0, 0, 0]), 0
    known, fp = [], []
    for kind in ("reflect", "scramble", "inject", "plain"):
        for p in sorted((run_dir / kind).glob("*.json")):
            r = json.loads(p.read_text())
            status[kind][r["status"]] += 1
            walls[kind].append(r.get("wall_s", 0))
            if r["status"] != "ok":
                continue
            good = [pk for pk in r["periodic"]["peaks"] if passes(pk)]
            kic = int(r["archive_id"])
            if kind in ("reflect", "scramble"):
                n = nulls[kind]
                n["stars"] += 1
                n["with_pass"] += bool(good)
                for b in {_bin(pk["period_days"], [30, 100, 300, 700.0001, 1000.0001]) for pk in good}:
                    n["bands"][b] += 1
            elif kind == "inject":
                inj = r["injection"]
                if inj["transits_with_data"] < 3:
                    continue
                key = (_bin(inj["target_snr"], SNR_BINS), _bin(inj["period_days"], P_BINS))
                hit = [pk for pk in good if abs(pk["period_days"] / inj["period_days"] - 1) <= 0.01]
                ep = [pk for pk in hit if abs(((pk["epoch"] - inj["epoch"] + inj["period_days"] / 2)
                                               % inj["period_days"]) - inj["period_days"] / 2) <= 0.1]
                keys = [(comp, key)]
                if mes is not None:
                    m = mes.get(str(kic))
                    if m is None:
                        no_mes += 1
                    else:
                        keys.append((comp_mes, (_bin(m["mes"], MES_BINS), key[1])))
                for table, k in keys:
                    c = table[k]
                    c[0] += bool(hit)
                    c[1] += bool(ep)
                    c[2] += 1
            else:
                for lab, period, name in kois.get(kic, []):
                    hit = any(abs(pk["period_days"] / period - 1) <= 0.01 for pk in good)
                    (known if lab == "known" else fp).append({"kic": kic, "koi": name, "period": period, "pass": hit})
    k_long = [k for k in known if k["period"] >= 100]
    return {
        "schema": "coldworlds.calv-search-stage.v1", "vetting_applied": False,
        "R7_cost": {k: {"jobs": len(v), "median_s": float(np.median(v)), "p95_s": float(np.percentile(v, 95)),
                        **dict(status[k])} for k, v in walls.items() if v},
        "R3_nulls_search_stage": {k: {"stars": v["stars"], "with_pass": v["with_pass"],
                                      "fraction": v["with_pass"] / v["stars"] if v["stars"] else None,
                                      "wilson95": wilson(v["with_pass"], v["stars"]), "by_band": dict(v["bands"])}
                                  for k, v in nulls.items()},
        "R2_completeness": [{"snr_bin": s, "period_bin": pb, "recovered": c[0], "epoch_ok": c[1], "n": c[2],
                             "wilson95": wilson(c[0], c[2])} for (s, pb), c in sorted(comp.items(), key=str)],
        **({"R2_completeness_mes": {"bins": [{"mes_bin": s, "period_bin": pb, "recovered": c[0], "epoch_ok": c[1],
                                              "n": c[2], "wilson95": wilson(c[0], c[2])}
                                             for (s, pb), c in sorted(comp_mes.items(), key=str)],
                                    "injections_without_mes": no_mes}} if mes is not None else {}),
        "R1_known": {"planets": len(known), "recovered": sum(k["pass"] for k in known),
                     "wilson95": wilson(sum(k["pass"] for k in known), len(known)),
                     "long_ge_100d": {"planets": len(k_long), "recovered": sum(k["pass"] for k in k_long),
                                      "wilson95": wilson(sum(k["pass"] for k in k_long), len(k_long))},
                     "misses": [k for k in known if not k["pass"]]},
        "R5_false_positives_search_stage": {"kois": len(fp), "reach_dec14": sum(f["pass"] for f in fp)},
    }


def _pct(x):
    return "n/a" if x is None else f"{100 * x:.1f}%"


def _ci(w):
    return "n/a" if w[0] is None else f"{max(0.0, 100 * w[0]):.0f}-{min(100.0, 100 * w[1]):.0f}%"


def _order(b, col):
    def lead(x):
        x = str(x)
        if x.startswith("<"):
            return float("-inf")
        return float(x[: x.index("-", 1)]) if "-" in x[1:] else float(x.rstrip("+"))
    return (lead(b["period_bin"]), lead(b[col]))


def render_md(s, seal=None):
    """Markdown tables generated from score() output only, so every number in the page is recomputable."""
    L = ["# CAL-V search-stage results (CAL-14)", "",
         "Generated by `python -m src.calv_score` from the sealed receipts; no vetting applied. "
         "Every number below is recomputed from `search-stage.json`.", ""]
    if seal:
        L += [f"Seal: {seal}", ""]
    r1 = s["R1_known"]
    L += ["## R1: known planets (confirmed KOIs, 30-730 d)", "",
          f"Recovered {r1['recovered']}/{r1['planets']} (95% {_ci(r1['wilson95'])}); at >= 100 d "
          f"{r1['long_ge_100d']['recovered']}/{r1['long_ge_100d']['planets']} "
          f"(95% {_ci(r1['long_ge_100d']['wilson95'])}).", ""]
    if r1["misses"]:
        L += ["Misses: " + ", ".join(f"{m['koi']} ({m['period']:.1f} d)" for m in r1["misses"]), ""]
    for key, label, col in (("R2_completeness", "target SNR", "snr_bin"),):
        L += [f"## R2: injection completeness by {label} and period", "",
              f"| {label} | period (d) | recovered | n | share | 95% | epoch within 0.1 d |", "|---|---|---|---|---|---|---|"]
        L += [f"| {b[col]} | {b['period_bin']} | {b['recovered']} | {b['n']} | {_pct(b['recovered'] / b['n'])} | "
              f"{_ci(b['wilson95'])} | {b['epoch_ok']} |" for b in sorted(s[key], key=lambda b: _order(b, col))]
        L += [""]
    if "R2_completeness_mes" in s:
        m = s["R2_completeness_mes"]
        L += ["## R2 by MES (DEC-18: judged on duration-scale SNR)", "",
              "| MES | period (d) | recovered | n | share | 95% | epoch within 0.1 d |", "|---|---|---|---|---|---|---|"]
        L += [f"| {b['mes_bin']} | {b['period_bin']} | {b['recovered']} | {b['n']} | {_pct(b['recovered'] / b['n'])} | "
              f"{_ci(b['wilson95'])} | {b['epoch_ok']} |" for b in sorted(m["bins"], key=lambda b: _order(b, "mes_bin"))]
        L += ["", f"Injections without an MES row: {m['injections_without_mes']}.", ""]
    L += ["## R3: null stars with a DEC-14 pass (search stage, before vetting)", "",
          "| null | stars | with a pass | share | 95% | by band (stars) |", "|---|---|---|---|---|---|"]
    for k, v in sorted(s["R3_nulls_search_stage"].items()):
        L += [f"| {k} | {v['stars']} | {v['with_pass']} | {_pct(v['fraction'])} | {_ci(v['wilson95'])} | "
              + ", ".join(f"{b}: {n}" for b, n in sorted(v["by_band"].items(), key=str)) + " |"]
    r5 = s["R5_false_positives_search_stage"]
    L += ["", "## R5: false-positive KOIs reaching DEC-14 (vetting must reject these)", "",
          f"{r5['reach_dec14']}/{r5['kois']} false-positive KOIs reach the search rule.", "",
          "## R7: cost per job", "", "| kind | jobs | median s | 95th pct s | statuses |", "|---|---|---|---|---|"]
    for k, v in sorted(s["R7_cost"].items()):
        st = ", ".join(f"{a}: {b}" for a, b in v.items() if a not in ("jobs", "median_s", "p95_s"))
        L += [f"| {k} | {v['jobs']} | {v['median_s']:.0f} | {v['p95_s']:.0f} | {st} |"]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    argv = sys.argv[1:]
    mes = None
    if "--mes" in argv:
        i = argv.index("--mes")
        mes = json.loads(Path(argv[i + 1]).read_text())
        argv = argv[:i] + argv[i + 2:]
    md = None
    if "--md" in argv:
        i = argv.index("--md")
        md = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    out = score(argv[0], argv[1], mes)
    Path(argv[2]).write_text(json.dumps(out, indent=1) + "\n")
    if md:
        seal = Path(argv[0], "DONE")
        note = None
        if seal.exists():
            import hashlib
            d = json.loads(seal.read_text())
            note = (f"`{seal}` sha256 `{hashlib.sha256(seal.read_bytes()).hexdigest()}`: {d['valid']}/{d['jobs']} "
                    f"receipts valid, {len(d['bad'])} bad, queue sha256 `{d['queue_sha256'][:12]}...`")
        Path(md).write_text(render_md(out, note))
