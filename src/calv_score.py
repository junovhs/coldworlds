"""CAL-14: search-stage numbers from a sealed CAL-V run (before any vetting).

R1 known planets: each confirmed KOI (30-730 d) on a searched host counts as recovered if a DEC-14-passing
   peak matches its period within 1%; Wilson 95% bounds.
R2 completeness: injections with >= 3 transits with data, recovered = a DEC-14-passing peak within 1% of the
   planted period (and epoch within 0.1 d, reported separately), by target-SNR bin and period bin.
R3 nulls: stars with >= 1 passing peak, per null kind, by period band (search stage only).
R5 false positives: false-positive KOIs reaching DEC-14 (search stage only; vetting must reject them).
R7 cost: wall seconds per job (median, 95th percentile) by kind; skip and failure counts.
Usage: python -m src.calv_score <run_dir> <koi_csv> <out.json>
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
            return f"{edges[i]:g}-{edges[i + 1]:.0f}"
    return None


def score(run_dir, koi_csv):
    run_dir = Path(run_dir)
    kois = koi_periods(koi_csv)
    walls, status = defaultdict(list), defaultdict(lambda: defaultdict(int))
    nulls = defaultdict(lambda: {"stars": 0, "with_pass": 0, "bands": defaultdict(int)})
    comp = defaultdict(lambda: [0, 0, 0])            # recovered, recovered with epoch ok, total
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
                c = comp[key]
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
        "R1_known": {"planets": len(known), "recovered": sum(k["pass"] for k in known),
                     "wilson95": wilson(sum(k["pass"] for k in known), len(known)),
                     "long_ge_100d": {"planets": len(k_long), "recovered": sum(k["pass"] for k in k_long),
                                      "wilson95": wilson(sum(k["pass"] for k in k_long), len(k_long))},
                     "misses": [k for k in known if not k["pass"]]},
        "R5_false_positives_search_stage": {"kois": len(fp), "reach_dec14": sum(f["pass"] for f in fp)},
    }


if __name__ == "__main__":
    out = score(sys.argv[1], sys.argv[2])
    Path(sys.argv[3]).write_text(json.dumps(out, indent=1) + "\n")
