"""CAL-32 / DEC-27 Gate A: period-routed detrending (RT) scored offline from existing receipts.

RT runs two independent 6-pass searches, one on the 1.5 d detrended curve and one on the 3.0 d curve, and keeps
DEC-14-passing peaks from the 1.5 d search below CUT_DAYS and from the 3.0 d search at or above it, de-duplicated
within 1% in period. Because the searches are independent, RT's result for a star follows exactly from the two
receipts already on disk: CAL-V (3.0 d, v1) and R1-W15 / R3-W15 (1.5 d). With cut = +inf this is plain 1.5 d
(W15); with cut = 0 it is v1. Fixed in DEC-27 before anything here was computed.

  python -m src.routed_window CALV_RUN R1W15_RUN R3W15_RUN R3_SELECTION KOI_CSV PROBE_JSON OUT_JSON [--md OUT_MD]

Gate A (DEC-27): A1 R1_RT >= 250/290 and RT null ratio <= 1.25 -> RT; A2 otherwise the lower null ratio among
{RT, W15} with R1 >= 250; A3 bootstrap of the selection rule on the R1 MES grid (10,000 resamples, seed
20261212); picked in < 80% -> continue, report R1 as selection-dependent, rely on Gate C.
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np

from src.transit_consistency import passes

CUT_DAYS = 300.0
SHORT, LONG = "1.5", "3.0"
WINDOWS = ("0.5", "0.75", "1.0", "1.5", "3.0")
R1_GATE, RATIO_GATE, PICK_GATE = 250, 1.25, 0.80
N_BOOT, SEED, MES_MIN = 10_000, 20261212, 10.0
MATCH = 0.01


def passing_periods(receipt):
    if receipt is None or receipt.get("status") != "ok":
        return None
    return [pk["period_days"] for pk in receipt["periodic"]["peaks"] if passes(pk)]


def dedupe(periods, tol=MATCH):
    out = []
    for p in sorted(periods):
        if not any(abs(p / q - 1) <= tol for q in out):
            out.append(p)
    return out


def routed(short_periods, long_periods, cut=CUT_DAYS):
    """Accepted periods under routing, or None when either search is missing."""
    if short_periods is None or long_periods is None:
        return None
    return dedupe([p for p in short_periods if p < cut] + [p for p in long_periods if p >= cut])


def _load(path):
    return json.loads(Path(path).read_text()) if Path(path).exists() else None


def r1(calv_run, w15_run, koi_csv, cut=CUT_DAYS):
    from src.vetting_tune import koi_periods
    rows = []
    for kic, entries in sorted(koi_periods(koi_csv).items()):
        known = [(per, name) for lab, per, name in entries if lab == "known"]
        if not known:
            continue
        lo = passing_periods(_load(Path(calv_run) / "plain" / f"{kic}.json"))
        sh = passing_periods(_load(Path(w15_run) / "plain" / f"{kic}.json"))
        acc = routed(sh, lo, cut)
        for per, name in known:
            rows.append({"kic": kic, "koi": name, "period": per,
                         "found": None if acc is None else any(abs(p / per - 1) <= MATCH for p in acc)})
    return rows


def nulls(calv_run, r3_run, selection, cut=CUT_DAYS):
    """Paired estimator of src.r3_pair_compare with routing: jobs passing at 3.0 d count in full, the random
    sample of non-passing jobs is scaled to all of them."""
    sel = json.loads(Path(selection).read_text())
    out = {}
    for group, jobs in (("passing_at_3d", sel["passing_at_3d"]), ("sample", sel["random_non_passing"])):
        res = []
        for j in jobs:
            kind, kic = j.split()
            acc = routed(passing_periods(_load(Path(r3_run) / kind / f"{kic}.json")),
                         passing_periods(_load(Path(calv_run) / kind / f"{kic}.json")), cut)
            res.append(None if acc is None else bool(acc))
        out[group] = res
    a = [x for x in out["passing_at_3d"] if x is not None]
    b = [x for x in out["sample"] if x is not None]
    n_rest = sel["tune_non_passing_total"]
    total = n_rest + len(sel["passing_at_3d"])
    rate = (sum(a) + sum(b) * n_rest / len(b)) / total
    base = len(sel["passing_at_3d"]) / total
    return {"passing_at_3d_still_pass": [sum(a), len(a)], "sample_now_pass": [sum(b), len(b)],
            "missing": sum(x is None for g in out.values() for x in g),
            "rate": rate, "rate_3d": base, "ratio": rate / base}


def argmax_window(counts):
    """Window with the most planets at MES >= 10; ties go to the longer window."""
    best = None
    for w in WINDOWS:   # ascending, so >= hands ties to the longer window
        if best is None or counts[w] >= counts[best]:
            best = w
    return best


def bootstrap(probe_rows, n=N_BOOT, seed=SEED, cut=CUT_DAYS):
    mes = np.array([[r["by_window"][w]["mes"] >= MES_MIN for w in WINDOWS] for r in probe_rows])
    short = np.array([r["period"] < cut for r in probe_rows])
    rng = np.random.default_rng(seed)
    plain, legs = {}, {}
    for _ in range(n):
        idx = rng.integers(0, len(probe_rows), len(probe_rows))
        pick = lambda m: argmax_window(dict(zip(WINDOWS, mes[idx][m].sum(axis=0))))
        p = pick(np.ones(len(idx), bool))
        s, l = pick(short[idx]), pick(~short[idx])
        plain[p] = plain.get(p, 0) + 1
        legs[f"{s}/{l}"] = legs.get(f"{s}/{l}", 0) + 1
    full = dict(zip(WINDOWS, mes.sum(axis=0).tolist()))
    return {"resamples": n, "seed": seed, "full_sample_counts": full, "plain_picks": plain, "routed_picks": legs,
            "w15_share": plain.get(SHORT, 0) / n, "rt_share": legs.get(f"{SHORT}/{LONG}", 0) / n}


def gate_a(r1_rt, r1_w15, ratio_rt, ratio_w15, boot):
    if r1_rt >= R1_GATE and ratio_rt <= RATIO_GATE:
        chosen, why = "RT", "A1"
    else:
        ok = [(ratio, name) for name, r, ratio in (("RT", r1_rt, ratio_rt), ("W15", r1_w15, ratio_w15)) if r >= R1_GATE]
        chosen, why = (min(ok)[1], "A2") if ok else (None, "A2: neither reaches 250/290")
    share = {"RT": boot["rt_share"], "W15": boot["w15_share"]}.get(chosen)
    return {"chosen": chosen, "rule": why, "pick_share": share,
            "selection_dependent": None if share is None else share < PICK_GATE}


def wilson(k, n, z=1.959963984540054):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [c - h, c + h]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for a in ("calv_run", "r1w15_run", "r3w15_run", "selection", "koi_csv", "probe", "out"):
        ap.add_argument(a)
    ap.add_argument("--md")
    a = ap.parse_args(argv)
    res = {"check": "DEC-27 Gate A", "cut_days": CUT_DAYS, "configs": {}}
    for name, cut in (("v1", 0.0), ("W15", math.inf), ("RT", CUT_DAYS)):
        allrows = r1(a.calv_run, a.r1w15_run, a.koi_csv, cut)
        # R1's planets are the known KOIs on hosts both runs searched (the 290); others have no receipt here
        rows = [r for r in allrows if r["found"] is not None]
        k = sum(r["found"] for r in rows)
        res["configs"][name] = {"r1": k, "planets": len(rows), "kois_without_receipts": len(allrows) - len(rows),
                                "r1_wilson95": wilson(k, len(rows)),
                                "nulls": nulls(a.calv_run, a.r3w15_run, a.selection, cut), "rows": rows}
    boot = bootstrap(json.loads(Path(a.probe).read_text())["rows"])
    res["bootstrap"] = boot
    c = res["configs"]
    res["gate_a"] = gate_a(c["RT"]["r1"], c["W15"]["r1"], c["RT"]["nulls"]["ratio"], c["W15"]["nulls"]["ratio"], boot)
    Path(a.out).write_text(json.dumps(res, indent=1) + "\n")
    if a.md:
        Path(a.md).write_text(render(res))
    print(json.dumps({k: {x: v[x] for x in ("r1", "planets", "kois_without_receipts")} | {"ratio": v["nulls"]["ratio"]}
                      for k, v in c.items()}, indent=1))
    print(json.dumps({"gate_a": res["gate_a"], "full": boot["full_sample_counts"], "plain": boot["plain_picks"],
                      "routed": boot["routed_picks"]}, indent=1))


def render(res):
    c, g, b = res["configs"], res["gate_a"], res["bootstrap"]
    L = ["# DEC-27 Gate A: routed detrending scored from existing receipts", "",
         "Produced by `python -m src.routed_window` from sealed CAL-V (3.0 d), R1-W15 and R3-W15 (1.5 d) receipts. "
         f"RT keeps 1.5 d peaks below {res['cut_days']:g} d and 3.0 d peaks at or above it (DEC-27, committed before "
         "this was computed). Search stage only.", "",
         "| Configuration | R1 | Wilson 95% | Null jobs passing at 3.0 d that still pass | Sampled others that pass | Null rate | Ratio to v1 |",
         "|---|---|---|---|---|---|---|"]
    for name in ("v1", "W15", "RT"):
        x, n = c[name], c[name]["nulls"]
        lo, hi = x["r1_wilson95"]
        L.append(f"| {name} | {x['r1']}/{x['planets']} | {100 * lo:.1f}-{100 * hi:.1f}% | "
                 f"{n['passing_at_3d_still_pass'][0]}/{n['passing_at_3d_still_pass'][1]} | "
                 f"{n['sample_now_pass'][0]}/{n['sample_now_pass'][1]} | {100 * n['rate']:.1f}% | {n['ratio']:.2f} |")
    L += ["", f"**Gate A: {g['chosen']} ({g['rule']}).** Bars: R1 >= {R1_GATE}/290 and null ratio <= {RATIO_GATE}.", "",
          f"A3 bootstrap ({b['resamples']:,} resamples, seed {b['seed']}): full-sample planets at MES >= 10 by window "
          + ", ".join(f"{w} d {b['full_sample_counts'][w]}" for w in WINDOWS) + ".",
          f"- Plain rule picks: " + ", ".join(f"{w} d {v}" for w, v in sorted(b["plain_picks"].items(), key=lambda kv: float(kv[0]))),
          f"- Routed rule picks (short leg / long leg): " + ", ".join(f"{k} {v}" for k, v in sorted(b["routed_picks"].items(), key=lambda kv: -kv[1])),
          f"- The chosen configuration is picked in {100 * (g['pick_share'] or 0):.1f}% of resamples"
          + (": **below 80%, so R1 is reported as selection-dependent and Gate C carries the claim.**"
             if g["selection_dependent"] else ": at least 80%.")]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
