"""VET-13: tune vetting v1 as a combination on the CAL-V pause slice, freeze it, judge the held-out half once.

Rows come from src.vetting_tune.collect (DEC-14-passing peaks labelled null / inj_recovered / known / fp,
split by star). Same-channel coincidence is merged from the calibrated re-test (Amendment 2, per-neighbour
empirical p <= 0.01): `nbr_max_hit_fraction` is the largest share of an event's checked neighbours that dip
with it. Peaks with no calibrated check (known and fp rows) carry None and are never vetoed by it.

  tune     writes the frozen rule (never overwrites) from tune-side rows only
  holdout  evaluates that frozen rule on the held-out side once (refuses a second look) and adds the
           VET-13 resume test: kill >= 50% of held-out null false alarms and <= 10% of held-out recovered
           injections, overall and in 300-700 d

    python -m src.vetting_calv13 tune    RUN KOI_CSV AMENDMENT2_JSON RULE_JSON
    python -m src.vetting_calv13 holdout RUN KOI_CSV AMENDMENT2_JSON RULE_JSON RECEIPT_JSON
"""
import json
import sys
from pathlib import Path

from src.vetting_rule import decide, evaluate_holdout, freeze, tune
from src.vetting_tune import collect, side
from src.vetting_v1 import in_band

RESUME_NULL_KILL = 0.50
RESUME_INJ_KILL = 0.10


def _key(kind, kic, pass_number, period):
    return (kind, int(kic), int(pass_number), round(float(period), 3))


def merge_neighbours(rows, detail):
    det = {_key(d["kind"], d["kic"], d["pass_number"], d["period_days"]): d for d in detail}
    for r in rows:
        d = det.get(_key(r["kind"], r["kic"], r["pass_number"], r["period_days"]))
        r["nbr_max_hit_fraction"] = d["max_hit_fraction"] if d else None
    return rows


def build_rows(run, koi_csv, amendment2):
    detail = json.loads(Path(amendment2).read_text())["criterion3"]["same_channel_detail"]
    return merge_neighbours(collect(run, koi_csv), detail)


def null_curves(run, which):
    """Null light curves (reflect + scramble receipts with status ok) on one side: the per-star denominator."""
    n = 0
    for kind in ("reflect", "scramble"):
        for p in Path(run, kind).glob("*.json"):
            if side(int(p.stem)) == which and json.loads(p.read_text()).get("status") == "ok":
                n += 1
    return n


def resume_test(rows, th):
    """VET-13's resume criterion on one side, overall and in 300-700 d. Kill means vetoed (not merely sent to
    the low-reliability list)."""
    out = {}
    for name, sel in (("all", lambda r: True), ("300_700", lambda r: in_band(r["period_days"]))):
        res = {}
        for lab in ("null", "inj_recovered"):
            rs = [r for r in rows if r["label"] == lab and sel(r)]
            k = sum(decide(r, th) == "veto" for r in rs)
            res[lab] = {"n": len(rs), "killed": k, "fraction": k / len(rs) if rs else None}
        n, i = res["null"]["fraction"], res["inj_recovered"]["fraction"]
        res["passes"] = n is not None and i is not None and n >= RESUME_NULL_KILL and i <= RESUME_INJ_KILL
        out[name] = res
    return out


def main(argv):
    cmd, run, koi, amd = argv[:4]
    rows = build_rows(run, koi, amd)
    if cmd == "tune":
        tr = [r for r in rows if r["side"] == "tune"]
        tuned = tune(tr, null_curves(run, "tune"))
        tuned["resume_test_tune"] = resume_test(tr, tuned["thresholds"])
        sha = freeze(tuned, tr, argv[4])
        print(json.dumps({"thresholds": tuned["thresholds"], "tune": tuned["resume_test_tune"],
                          "sha256": sha}, indent=1))
    elif cmd == "holdout":
        rule, receipt = argv[4], Path(argv[5])
        hr = [r for r in rows if r["side"] == "hold"]
        doc = evaluate_holdout(rule, hr, null_curves(run, "hold"), receipt)
        th = json.loads(Path(rule).read_text())["thresholds"]
        doc["resume_test"] = resume_test(hr, th)
        doc["peaks"] = [{k: r.get(k) for k in ("label", "kind", "kic", "pass_number", "period_days", "sde",
                                                "duration_ratio", "nbr_max_hit_fraction", "frac_within_1.5d",
                                                "year_phase_arc", "ref")} | {"decision": decide(r, th)}
                        for r in hr]
        receipt.write_text(json.dumps(doc, indent=2, sort_keys=True, default=str) + "\n")
        print(json.dumps({"stats": doc["stats"], "resume_test": doc["resume_test"]}, indent=1, default=str))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
