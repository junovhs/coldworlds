"""R8 (DEC-17): score the novelty matcher (src.novelty) on sealed CAL-V receipts.

R8 passes when 100% of recovered known planets (R1: confirmed KOI, 30-730 d, a DEC-14-passing peak within 1% of
its period) come out `known` (never reported as new), and 0 recovered injections match as `known` (a planted planet is
new by construction). Planets matched to a different catalogue row than their own KOI (an EB-catalogue duplicate or a
sibling KOI) are listed separately: still known, but the attribution needs a look. Partial matches on injections are reported, not counted as false matches. Null passing
peaks are reported for context.

  python -m src.r8_score RUN KOI_CSV CATALOG OUT_JSON
"""
import json
import sys
from collections import Counter
from pathlib import Path

from src.novelty import load, match, peak_epochs
from src.transit_consistency import passes
from src.vetting_tune import koi_periods


def _near(p, q):
    return abs(p / q - 1) <= 0.01


def score(run, koi_csv, catalog):
    idx = load(catalog)
    kois = koi_periods(koi_csv)
    known, inj, nul = [], [], Counter()
    for kind in ("plain", "inject", "reflect", "scramble"):
        for p in sorted(Path(run, kind).glob("*.json")):
            r = json.loads(p.read_text())
            if r.get("status") != "ok":
                continue
            kic = int(r["archive_id"])
            good = [pk for pk in r["periodic"]["peaks"] if passes(pk)]
            if kind == "plain":
                for lab, period, name in kois.get(kic, []):
                    if lab != "known":
                        continue
                    hit = [pk for pk in good if _near(pk["period_days"], period)]
                    if hit:
                        m = match(kic, peak_epochs(r, hit[0]), idx)
                        known.append({"kic": kic, "koi": name, "status": m["status"], "matched_to":
                                      m["entry"]["name"] if m["entry"] else None, "ok": m["status"] == "known",
                                      "same_entry": bool(m["entry"]) and m["entry"]["name"].split()[0] == name})
            elif kind == "inject":
                hit = [pk for pk in good if _near(pk["period_days"], r["injection"]["period_days"])]
                if hit:
                    m = match(kic, peak_epochs(r, hit[0]), idx)
                    inj.append({"kic": kic, "status": m["status"],
                                "matched_to": m["entry"]["name"] if m["entry"] else None})
            else:
                for pk in good:
                    nul[(kind, match(kic, peak_epochs(r, pk), idx)["status"])] += 1
    k_ok = sum(k["ok"] for k in known)
    i_false = sum(i["status"] == "known" for i in inj)
    return {"check": "R8", "known_planets": len(known), "known_matched_correctly": k_ok,
            "injections": len(inj), "injections_matched_known": i_false,
            "injections_partial": sum(i["status"] == "partial" for i in inj),
            "passes": len(known) > 0 and k_ok == len(known) and i_false == 0,
            "null_passing_peaks": {f"{a}:{b}": n for (a, b), n in sorted(nul.items())},
            "known_failures": [k for k in known if not k["ok"]],
            "known_matched_to_other_entry": [k for k in known if k["ok"] and not k["same_entry"]],
            "injection_false_matches": [i for i in inj if i["status"] == "known"]}


if __name__ == "__main__":
    out = score(*sys.argv[1:4])
    Path(sys.argv[4]).write_text(json.dumps(out, indent=1) + "\n")
    print({k: v for k, v in out.items() if not isinstance(v, list)})
