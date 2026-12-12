"""CAL-31: paired null comparison, a run at another detrending window against CAL-V's receipts for the same jobs.

R3-W15 re-searched 463 CAL-V tune-half null jobs (reflect / scramble) at a 1.5 d window: every tune-half job
whose 3.0 d receipt has a DEC-14-passing peak, plus a hash-ordered sample of 400 of the rest (selection.json).
Counted per job (a job "passes" when any peak passes DEC-14, as src.calv_score counts R3 at search stage):

  persist   passers at 3.0 d that still pass
  new       sample jobs that pass now but did not at 3.0 d
  estimate  tune-half rate at the new window = (persist + new x non_passing_total / sample) / tune_total

with exact (Clopper-Pearson) 95% intervals on the two counts, by kind and by period band of the passing peaks.

  python -m src.r3_pair_compare RUN CALV_RUN SELECTION_JSON OUT_JSON OUT_MD
"""
import json
import sys
from pathlib import Path

from scipy.stats import beta

from src.transit_consistency import passes

BANDS = [30, 100, 300, 700.0001, 1000.0001]


def cp(k, n):
    if n == 0:
        return [None, None]
    return [float(beta.ppf(0.025, k, n - k + 1)) if k else 0.0, float(beta.ppf(0.975, k + 1, n - k)) if k < n else 1.0]


def band(p):
    for lo, hi in zip(BANDS, BANDS[1:]):
        if lo <= p < hi:
            return f"{lo}-{int(hi)}"
    return "other"


def passing(path):
    if not path.exists():
        return None
    r = json.loads(path.read_text())
    if r["status"] != "ok":
        return None
    return [pk["period_days"] for pk in r["periodic"]["peaks"] if passes(pk)]


def compare(run, calv_run, selection):
    sel = json.loads(Path(selection).read_text())
    rows = []
    for group, jobs in (("passing_at_3d", sel["passing_at_3d"]), ("sample", sel["random_non_passing"])):
        for j in jobs:
            kind, kic = j.split()
            new, old = passing(Path(run) / kind / f"{kic}.json"), passing(Path(calv_run) / kind / f"{kic}.json")
            rows.append({"group": group, "kind": kind, "kic": int(kic), "new_periods": new, "old_periods": old,
                         "passes_new": None if new is None else bool(new)})
    p_rows = [r for r in rows if r["group"] == "passing_at_3d" and r["passes_new"] is not None]
    s_rows = [r for r in rows if r["group"] == "sample" and r["passes_new"] is not None]
    persist, new = sum(r["passes_new"] for r in p_rows), sum(r["passes_new"] for r in s_rows)
    n_rest = sel["tune_non_passing_total"]
    tune_total = n_rest + len(sel["passing_at_3d"])
    est = (persist + new * n_rest / len(s_rows)) / tune_total if s_rows else None
    by_kind = {}
    for kind in ("reflect", "scramble"):
        pk = [r for r in p_rows if r["kind"] == kind]
        sk = [r for r in s_rows if r["kind"] == kind]
        by_kind[kind] = {"persist": sum(r["passes_new"] for r in pk), "passing_at_3d": len(pk),
                         "new": sum(r["passes_new"] for r in sk), "sample": len(sk)}
    bands = {}
    for r in rows:
        for p in (r["new_periods"] or []):
            if r["group"] == "sample":
                bands.setdefault(band(p), [0, 0])[0] += 1
        for p in (r["old_periods"] or []):
            bands.setdefault(band(p), [0, 0])[1] += 1
    return {"schema": "coldworlds.r3-pair-compare.v1", "vetting_applied": False,
            "missing_receipts": sum(r["passes_new"] is None for r in rows),
            "persist": persist, "passing_at_3d": len(p_rows), "persist_ci95": cp(persist, len(p_rows)),
            "new": new, "sample": len(s_rows), "new_ci95": cp(new, len(s_rows)),
            "tune_total": tune_total, "rate_3d": len(sel["passing_at_3d"]) / tune_total, "rate_new_estimate": est,
            "ratio": est / (len(sel["passing_at_3d"]) / tune_total) if est is not None else None,
            "by_kind": by_kind, "peaks_by_band_new_sample_vs_old_all": bands, "rows": rows}


def render(s):
    L = ["# CAL-31: null false alarms at a 1.5 d window, paired with CAL-V (search stage)", "",
         "Same null curves, same transforms; only the detrending window differs. Produced by "
         "`python -m src.r3_pair_compare`.", "",
         f"- Null jobs that passed DEC-14 at 3.0 d and still pass at 1.5 d: **{s['persist']}/{s['passing_at_3d']}** "
         f"(95% {100 * s['persist_ci95'][0]:.0f}-{100 * s['persist_ci95'][1]:.0f}%).",
         f"- Sample jobs that did not pass at 3.0 d and pass at 1.5 d: **{s['new']}/{s['sample']}** "
         f"(95% {100 * s['new_ci95'][0]:.1f}-{100 * s['new_ci95'][1]:.1f}%).",
         f"- Estimated tune-half search-stage rate: **{100 * s['rate_new_estimate']:.1f}%** at 1.5 d against "
         f"{100 * s['rate_3d']:.1f}% at 3.0 d (ratio {s['ratio']:.2f}).",
         f"- Missing receipts: {s['missing_receipts']}.", "", "| Kind | Persist | New in sample |", "|---|---|---|"]
    for k, v in s["by_kind"].items():
        L.append(f"| {k} | {v['persist']}/{v['passing_at_3d']} | {v['new']}/{v['sample']} |")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    run, calv, sel, out_json, out_md = sys.argv[1:6]
    s = compare(run, calv, sel)
    Path(out_json).write_text(json.dumps(s, indent=1) + "\n")
    Path(out_md).write_text(render(s))
    print({k: s[k] for k in ("persist", "passing_at_3d", "new", "sample", "rate_3d", "rate_new_estimate", "ratio")})
