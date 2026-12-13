"""CAL-38 / DEC-27 Gate B2: re-tune vetting under routed detrending (RT) on the sealed tune half.

DEC-27 B2 (fixed before any number here was computed): vetting re-tuned on the tune half must give main-list noise
stars <= 2 and low-list noise stars <= 12 while main-list planted recovery is >= v1 at 3.0 d + 15. If that can't be
met without giving back B1's gain, DEC-27 reverts to 3.0 d.

Method (the existing tools, nothing new tuned):
  rows      src.vetting_tune.rows_for on both searches of every tune-side job: 1.5 d receipts (CALV-W15 stage tune,
            R3-W15, R1-W15) for peaks below 300 d, CAL-V's 3.0 d receipts at or above 300 d; a 3.0 d row within 1%
            in period of a kept 1.5 d row of the same job and label is dropped (src.routed_window's de-duplication).
            Each row carries `window`. Stage hold is never read.
  mirrored  DEC-25 accounting (src.null_accounting.is_mirrored) from noise measurements made on the window the
            peak came from; a reflected row with fewer than MIRROR_MIN_EVENTS events can't be mirrored, so only
            1.5 d reflected rows with >= 10 events need measuring (threshold-independent, done before tuning).
  tune      src.vetting_rule.tune on the RT rows with vetting v1's recorded grid and planted-loss budget (5%), at
            most 5 thresholds, the DEC-25 main-list tier fixed. Frozen with src.vetting_rule.freeze (never
            overwritten).
  baseline  vetting v1 (docs/reports/CAL-V/vetting-v1-rule-1.json) on CAL-V's 3.0 d tune rows, same counting.

Counts: noise stars per DEC-25 (a star counts once on the best list any of its noise peaks reaches, mirrored
peaks excluded, both null families summed); planted main-list recovery = injection jobs with a recovered row on
the main list.

  python -m src.gate_b2 rows OUT_ROWS_JSON              (also lists the reflected rows that need measuring)
  python -m src.gate_b2 measure ROWS_JSON OUT_MEAS_JSON [--workers 2]
  python -m src.gate_b2 score ROWS_JSON MEAS_JSON RULE_OUT B2_JSON [--md B2_MD]
"""
import argparse
import json
import os
from pathlib import Path

from src.null_accounting import MIRROR_MIN_EVENTS, is_mirrored
from src.routed_window import CUT_DAYS, MATCH
from src.vetting_tune import koi_periods, rows_for, side

KINDS = ("inject", "reflect", "scramble", "plain")
CALV_RUN = "docs/reports/CAL-V/run"
W15_DIRS = ("docs/reports/CALV-W15/tune", "docs/reports/R3-W15/run", "docs/reports/R1-W15/run")
KOI_CSV = "docs/reports/CAL-V/koi-30-730.csv"
V1_RULE = "docs/reports/CAL-V/vetting-v1-rule-1.json"
MEAS_30 = "docs/reports/CAL-V/vet19-noise.json"
MEAS_15 = ("docs/reports/R3-W15/noise-measure.json",)
NOISE_MAIN_MAX, NOISE_LOW_MAX, PLANTED_GAIN_MIN = 2, 12, 15
FORBIDDEN = "CALV-W15/hold"


def _guard(path):
    if FORBIDDEN in str(Path(path)):
        raise ValueError(f"B2 must never read stage hold: {path}")


def _load(path):
    _guard(path)
    return json.loads(Path(path).read_text())


def routed_rows(short_rows, long_rows, cut=CUT_DAYS, tol=MATCH):
    """RT rows for one job: 1.5 d rows below cut, 3.0 d rows at or above it, cross-window duplicates dropped."""
    keep = [dict(r, window="1.5") for r in short_rows if r["period_days"] < cut]
    for r in long_rows:
        if r["period_days"] < cut:
            continue
        if any(k["label"] == r["label"] and abs(r["period_days"] / k["period_days"] - 1) <= tol for k in keep):
            continue
        keep.append(dict(r, window="3.0"))
    return keep


def build(calv_run=CALV_RUN, w15_dirs=W15_DIRS, koi_csv=KOI_CSV, side_name="tune"):
    """RT rows, v1 (3.0 d) rows, null-curve counts and job accounting for one side."""
    for d in (calv_run, *w15_dirs):
        _guard(d)
    kois = koi_periods(koi_csv)
    rt, v1, curves, acct, problems = [], [], {"reflect": 0, "scramble": 0}, {}, []
    for kind in KINDS:
        a = acct.setdefault(kind, {"jobs": 0, "ok_both": 0, "skipped_both": 0})
        for p in sorted(Path(calv_run, kind).glob("*.json")):
            if not p.stem.isdigit() or side(int(p.stem)) != side_name:
                continue
            a["jobs"] += 1
            hits = [Path(d, kind, p.name) for d in w15_dirs if Path(d, kind, p.name).exists()]
            if len(hits) != 1:
                problems.append(f"{kind} {p.stem}: {len(hits)} 1.5 d receipts")
                continue
            r30, r15 = _load(p), _load(hits[0])
            s30, s15 = r30.get("status"), r15.get("status")
            if s30 != "ok" and s15 != "ok":
                a["skipped_both"] += 1
                continue
            if s30 != "ok" or s15 != "ok":
                problems.append(f"{kind} {p.stem}: skipped on one window only")
                continue
            a["ok_both"] += 1
            if kind in curves:
                curves[kind] += 1
            long_rows = rows_for(kind, r30, kois)
            v1 += [dict(r, window="3.0") for r in long_rows]
            rt += routed_rows(rows_for(kind, r15, kois), long_rows)
    return {"rt": rt, "v1": v1, "null_curves": curves, "accounting": acct, "problems": problems}


def _key(r):
    return (r["kind"], r["kic"], r["pass_number"], r["window"])


def needs_measuring(rows):
    """1.5 d reflected null rows that could be mirrored astrophysics (>= MIRROR_MIN_EVENTS events with data)."""
    return [r for r in rows if r["label"] == "null" and r["kind"] == "reflect" and r["window"] == "1.5"
            and r["n_events"] >= MIRROR_MIN_EVENTS]


def load_measurements(meas_30=MEAS_30, meas_15=MEAS_15, extra=None):
    out = {}
    for path, win in [(meas_30, "3.0")] + [(m, "1.5") for m in meas_15]:
        for m in _load(path)["rows"]:
            if "error" not in m:
                out[(m["kind"], m["kic"], m["pass_number"], win)] = m
    if extra:
        for m in _load(extra)["rows"]:
            if "error" not in m:
                out[(m["kind"], m["kic"], m["pass_number"], m.get("window", "1.5"))] = m
    return out


def flag_mirrored(rows, measured):
    for r in rows:
        r["mirrored_astrophysics"] = bool(r["label"] == "null" and is_mirrored(r, measured.get(_key(r))))
    return rows


def planted_main(rows, th):
    from src.vetting_rule import decide
    return len({r["kic"] for r in rows if r["label"] == "inj_recovered" and decide(r, th) == "main"})


def noise(rows, th, measured, curves):
    """DEC-25 noise stars per family, counted as src.null_accounting.account does (a star counts once, on the best
    list any of its noise peaks reaches; mirrored peaks leave the noise term; unmeasured peaks stay noise). Done here
    rather than through account() because account() keys measurements by (kind, kic, pass) and RT rows of the two
    windows can share a pass number; rows must already carry `mirrored_astrophysics` (flag_mirrored)."""
    from src.vetting_rule import decide
    rank = {"main": 2, "low": 1}
    fam = {k: {"curves": curves.get(k, 0), "stars": {}} for k in ("reflect", "scramble")}
    peaks = []
    for r in rows:
        if r["label"] != "null" or r["kind"] not in fam:
            continue
        lst = decide(r, th)
        if lst == "veto":
            continue
        m = measured.get(_key(r))
        mir = bool(r.get("mirrored_astrophysics"))
        peaks.append({"kind": r["kind"], "kic": r["kic"], "window": r["window"], "pass_number": r["pass_number"],
                      "period_days": round(r["period_days"], 3), "n_good": r["n_good"], "list": lst,
                      "measured": m is not None, "class": "mirrored" if mir else "noise"})
        s = fam[r["kind"]]["stars"].setdefault(r["kic"], {"noise": None, "mirrored": False})
        if mir:
            s["mirrored"] = True
        elif s["noise"] is None or rank[lst] > rank[s["noise"]]:
            s["noise"] = lst
    out = {}
    for k, f in fam.items():
        st = f["stars"]
        out[k] = {"curves": f["curves"], "noise_main_stars": sum(v["noise"] == "main" for v in st.values()),
                  "noise_low_stars": sum(v["noise"] == "low" for v in st.values()),
                  "mirrored_only_stars": sum(v["mirrored"] and v["noise"] is None for v in st.values()),
                  "main_kics": sorted(x for x, v in st.items() if v["noise"] == "main"),
                  "low_kics": sorted(x for x, v in st.items() if v["noise"] == "low")}
    return {"main": sum(f["noise_main_stars"] for f in out.values()),
            "low": sum(f["noise_low_stars"] for f in out.values()),
            "accounting": {"families": out, "peaks": peaks}}


def score(rows_doc, measured, rule_out):
    from src.vetting_rule import freeze, stats, tune
    v1_rule = _load(V1_RULE)
    th_v1 = v1_rule["thresholds"]
    curves = rows_doc["null_curves"]
    n_curves = sum(curves.values())
    rt = flag_mirrored(rows_doc["rt"], measured)
    v1 = flag_mirrored(rows_doc["v1"], measured)
    missing = [_key(r) for r in needs_measuring(rt) if _key(r) not in measured]
    if missing:
        raise ValueError(f"unmeasured mirrored-eligible rows: {missing[:10]}")
    tuned = tune(rt, n_curves, grid=v1_rule["grid"], max_inj_loss=v1_rule["max_inj_loss"])
    rule_sha = None
    if rule_out:
        rule_sha = freeze(tuned, rt, rule_out)
    th = tuned["thresholds"]
    base = {"planted_main": planted_main(v1, th_v1), **{k: v for k, v in noise(v1, th_v1, measured, curves).items()
                                                        if k != "accounting"}}
    nz = noise(rt, th, measured, curves)
    res = {"planted_main": planted_main(rt, th), "main": nz["main"], "low": nz["low"]}
    # the same frozen v1 thresholds applied unchanged to RT rows (reference, not the B2 result)
    nz_u = noise(rt, th_v1, measured, curves)
    unchanged = {"planted_main": planted_main(rt, th_v1), "main": nz_u["main"], "low": nz_u["low"]}
    bars = {"noise_main_max": NOISE_MAIN_MAX, "noise_low_max": NOISE_LOW_MAX,
            "planted_main_min": base["planted_main"] + PLANTED_GAIN_MIN}
    checks = {"noise_main": res["main"] <= NOISE_MAIN_MAX, "noise_low": res["low"] <= NOISE_LOW_MAX,
              "planted_main": res["planted_main"] >= bars["planted_main_min"]}
    problems = list(rows_doc["problems"])
    unmeasured = [p for p in nz["accounting"]["peaks"] if not p["measured"]]
    verdict = "INVALID" if problems else ("PASS" if all(checks.values()) else "FAIL")
    return {"check": "DEC-27 Gate B2", "side": "tune", "verdict": verdict, "checks": checks, "bars": bars,
            "rt_retuned": res, "v1_baseline_3p0": base, "rt_with_v1_thresholds": unchanged,
            "thresholds": th, "v1_thresholds": th_v1, "rule_file": rule_out, "rule_sha256": rule_sha,
            "tune_stats": tuned["tune_stats"], "null_curves": curves, "accounting": rows_doc["accounting"],
            "problems": problems, "unmeasured_survivor_peaks": len(unmeasured),
            "survivors": nz["accounting"]["peaks"], "families": nz["accounting"]["families"],
            "n_rows": {"rt": len(rt), "v1": len(v1)}}


def render(s):
    r, b, u = s["rt_retuned"], s["v1_baseline_3p0"], s["rt_with_v1_thresholds"]
    on = {k: v for k, v in s["thresholds"].items() if v is not None}
    L = ["# DEC-27 Gate B2: vetting re-tuned under routed detrending (tune half)", "",
         "Produced by `python -m src.gate_b2 score` from the sealed tune half only (CALV-W15 stage tune, R3-W15, "
         "R1-W15 at 1.5 d below 300 d; CAL-V at 3.0 d at or above). Thresholds tuned by `src.vetting_rule.tune` with "
         "vetting v1's grid and 5% planted-loss budget, DEC-25 main-list tier fixed, mirrored astrophysics removed "
         "from the noise counts. Counts are stars (noise) and injection jobs (planted).", "",
         "| | Main-list noise stars | Low-list noise stars | Main-list planted planets |", "|---|---|---|---|",
         f"| v1 at 3.0 d (baseline) | {b['main']} | {b['low']} | {b['planted_main']} |",
         f"| RT, v1 thresholds unchanged (reference) | {u['main']} | {u['low']} | {u['planted_main']} |",
         f"| **RT, re-tuned (B2)** | **{r['main']}** | **{r['low']}** | **{r['planted_main']}** |",
         f"| Bar | <= {s['bars']['noise_main_max']} | <= {s['bars']['noise_low_max']} | >= {s['bars']['planted_main_min']} |",
         "", f"Re-tuned thresholds (frozen in `{s['rule_file']}`, sha256 {s['rule_sha256']}): {on}. "
         f"v1's: { {k: v for k, v in s['v1_thresholds'].items() if v is not None} }.", "",
         f"Null curves: {s['null_curves']}. Job accounting: {s['accounting']}. Problems: {s['problems'] or 'none'}. "
         f"Unmeasured surviving peaks (counted as noise): {s['unmeasured_survivor_peaks']}.", "",
         f"**B2 verdict: {s['verdict']}** (noise main {'ok' if s['checks']['noise_main'] else 'FAILS'}, noise low "
         f"{'ok' if s['checks']['noise_low'] else 'FAILS'}, planted {'ok' if s['checks']['planted_main'] else 'FAILS'}).",
         "", "| Family | KIC | Window | Pass | Period (d) | N_good | List | Class |", "|---|---|---|---|---|---|---|---|"]
    for p in sorted(s["survivors"], key=lambda p: (p["kind"], p["kic"], p["pass_number"])):
        L.append(f"| {p['kind']} | {p['kic']} | {p.get('window', '')} | {p['pass_number']} | {p['period_days']:.1f} | "
                 f"{p['n_good']} | {p['list']} | {p['class']} |")
    return "\n".join(L) + "\n"


def _measure_job(args):
    from src.vetting_noise import _job
    return _job(args)


def measure(rows_doc, out, workers=2):
    """Noise-measure the 1.5 d reflected rows that could be mirrored, on the 1.5 d curve. Resumable."""
    from concurrent.futures import ProcessPoolExecutor
    os.environ["COLDWORLDS_WOTAN_WINDOW"] = "1.5"
    todo = needs_measuring(rows_doc["rt"])
    done = _load(out)["rows"] if Path(out).exists() else []
    done = [d for d in done if "error" not in d]
    have = {(d["kind"], d["kic"], d["pass_number"]) for d in done}
    jobs = {}
    for r in todo:
        if (r["kind"], r["kic"], r["pass_number"]) in have:
            continue
        run = next(d for d in W15_DIRS if Path(d, r["kind"], f"{r['kic']}.json").exists())
        jobs.setdefault((run, r["kind"], r["kic"]), []).append(
            {k: r[k] for k in ("label", "kind", "kic", "pass_number", "period_days", "sde", "side")})
    print(f"{len(todo)} rows to measure, {len(have)} done, {len(jobs)} curves to rebuild", flush=True)
    with ProcessPoolExecutor(workers) as ex:
        for res in ex.map(_measure_job, [(run, k, kic, ps) for (run, k, kic), ps in jobs.items()]):
            done += [dict(r, window="1.5") for r in res]
            Path(out).write_text(json.dumps({"check": "CAL-38 mirrored measurement", "window": "1.5",
                                             "rows": done}, indent=1) + "\n")
    Path(out).write_text(json.dumps({"check": "CAL-38 mirrored measurement", "window": "1.5", "rows": done},
                                    indent=1) + "\n")
    return done


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("rows")
    a.add_argument("out")
    m = sub.add_parser("measure")
    m.add_argument("rows")
    m.add_argument("out")
    m.add_argument("--workers", type=int, default=2)
    s = sub.add_parser("score")
    for x in ("rows", "measured", "rule_out", "out"):
        s.add_argument(x)
    s.add_argument("--md")
    a = ap.parse_args(argv)
    if a.cmd == "rows":
        doc = build()
        Path(a.out).write_text(json.dumps(doc, indent=1, default=str) + "\n")
        print(json.dumps({"rt": len(doc["rt"]), "v1": len(doc["v1"]), "null_curves": doc["null_curves"],
                          "accounting": doc["accounting"], "problems": doc["problems"],
                          "to_measure": len(needs_measuring(doc["rt"]))}, indent=1))
    elif a.cmd == "measure":
        measure(_load(a.rows), a.out, a.workers)
    else:
        res = score(_load(a.rows), load_measurements(extra=a.measured if Path(a.measured).exists() else None),
                    a.rule_out)
        Path(a.out).write_text(json.dumps(res, indent=1, default=str) + "\n")
        if a.md:
            Path(a.md).write_text(render(res))
        print(json.dumps({k: res[k] for k in ("verdict", "checks", "bars", "rt_retuned", "v1_baseline_3p0",
                                              "rt_with_v1_thresholds", "thresholds")}, indent=1))


if __name__ == "__main__":
    main()
