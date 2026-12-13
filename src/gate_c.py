"""CAL-39 / DEC-27 Gate C: one-shot held-out evaluation of frozen vetting rule RT-1 under routed detrending (RT).

Governed by Captain's Ruling CW-CR-003 (Q9, 2026-12-13, filed in docs/orders/CW-CR-003.md before opening any
stage-hold receipt). All five criteria must hold simultaneously with zero accounting problems for PASS:

  1. Main-list noise stars <= 2          (reflected + scrambled pooled, DEC-25 mirrored accounting)
  2. Low-list noise stars <= 12          (DEC-25 low-reliability list)
  3. Main-list planted recovery >= v1+15 (paired against v1 at 3.0 d on the 620 held-out injection jobs)
  4. 300-730 d main-list planted >= v1-2 (paired on held-out injections with planted period in 300-730 d)
  5. Confirmed-planet vetting loss <= 5% (exact: vetoed_by_RT1 / recovered_at_search_under_RT <= 0.05)

Strict paired accounting (INVALID != PASS): any unexplained missing receipt, duplicate 1.5 d receipt,
different-planet injection mismatch, one-sided skip/failure, or seal mismatch makes the verdict INVALID.
One-shot: score refuses to overwrite an existing receipt.

  python -m src.gate_c rows OUT_ROWS_JSON [--calv-run ...] [--w15-dirs ...] [--jobs-hold ...] [--koi-csv ...]
  python -m src.gate_c measure ROWS_JSON OUT_MEAS_JSON [--calv-run ...] [--w15-dirs ...] [--workers 2]
  python -m src.gate_c score ROWS_JSON MEAS_JSON OUT_JSON [--md OUT_MD] [--rule ...] [--v1-rule ...] [--seal ...]
"""
import argparse
import hashlib
import json
import math
import multiprocessing
import os
from fractions import Fraction
from pathlib import Path

from scipy.stats import fisher_exact

from src.gate_b1 import SAME as SAME_INJ
from src.gate_b2 import flag_mirrored, noise, planted_main, routed_rows
from src.null_accounting import FISHER_P, MIRROR_MIN_EVENTS, upper95
from src.routed_window import CUT_DAYS
from src.vetting_rule import decide
from src.vetting_tune import koi_periods, rows_for, side

KINDS = ("inject", "reflect", "scramble", "plain")
CALV_RUN = "docs/reports/CAL-V/run"
W15_HOLD_DIRS = ("docs/reports/CALV-W15/hold", "docs/reports/R1-W15/run")
KOI_CSV = "docs/reports/CAL-V/koi-30-730.csv"
JOBS_HOLD = "docs/reports/CALV-W15/jobs-hold.txt"
HOLD_SEAL = "docs/reports/CALV-W15/hold-seal.json"
RULE_PATH = "docs/reports/CALV-W15/vetting-rt-rule-1.json"
RULE_SHA256 = "717affb997a39cbef7b84c10b9f54716610b9e0a3fda32ee583998a03cefd64e"
V1_RULE = "docs/reports/CAL-V/vetting-v1-rule-1.json"

NOISE_MAIN_MAX = 2
NOISE_LOW_MAX = 12
PLANTED_GAIN_MIN = 15
PLANTED_LONG_DELTA_MIN = -2
KNOWN_LOSS_MAX = Fraction(1, 20)  # exact 5.0%
LONG_BAND = (300.0, 730.0)


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify_seal(hold_dir, seal_path=HOLD_SEAL):
    """Verify every receipt listed in hold-seal.json matches its SHA-256 digest and status flags."""
    seal = json.loads(Path(seal_path).read_text())
    problems = []
    if seal.get("worker_exit") != 0:
        problems.append(f"seal worker_exit={seal.get('worker_exit')}")
    if seal.get("bad"):
        problems.append(f"seal bad={len(seal['bad'])}")
    if seal.get("failed_logs"):
        problems.append(f"seal failed_logs={len(seal['failed_logs'])}")
    if seal.get("valid") != seal.get("jobs"):
        problems.append(f"seal valid {seal.get('valid')} != jobs {seal.get('jobs')}")
    rec = seal.get("receipts", {})
    missing, mismatches = [], []
    for k, expected in rec.items():
        p = Path(hold_dir) / (k if k.endswith(".json") else f"{k}.json")
        if not p.exists():
            missing.append(k)
            continue
        exp = expected["sha256"] if isinstance(expected, dict) else expected
        if _sha256(p) != exp:
            mismatches.append(k)
    if missing:
        problems.append(f"seal missing receipts: {len(missing)} ({missing[:5]})")
    if mismatches:
        problems.append(f"seal digest mismatches: {len(mismatches)} ({mismatches[:5]})")
    return {"seal_path": str(seal_path), "seal_sha256": _sha256(seal_path),
            "jobs": seal.get("jobs"), "valid": seal.get("valid"),
            "checked": len(rec), "missing": len(missing), "mismatches": len(mismatches),
            "problems": problems}


def _in_long_band(period):
    return LONG_BAND[0] <= period <= LONG_BAND[1]


def _band_key(period):
    if period < LONG_BAND[0]:
        return "<300"
    if period <= LONG_BAND[1]:
        return "300-730"
    return ">730"


def build_hold(calv_run=CALV_RUN, w15_dirs=W15_HOLD_DIRS, koi_csv=KOI_CSV, jobs_hold_file=JOBS_HOLD):
    """Reconcile all hold-side jobs (CAL-V 3.0 d vs CALV-W15/hold + R1-W15 1.5 d) and build RT & v1 rows."""
    kois = koi_periods(koi_csv)
    rt, v1 = [], []
    curves = {"reflect": 0, "scramble": 0}
    acct = {}
    problems = []
    planted_by_band = {"<300": 0, "300-730": 0, ">730": 0}
    # DEC-27 diagnostic: share of passing 1.5 d null transits within 1.5 d (one window) of a data gap/edge
    gap_diag = {
        "all_1p5_null_peaks": {"peaks": 0, "transits": 0, "within_1p5d": 0},
        "rt_kept_1p5_null_peaks": {"peaks": 0, "transits": 0, "within_1p5d": 0},
    }
    seen_hold = set()

    for kind in KINDS:
        a = acct.setdefault(kind, {"jobs": 0, "ok_both": 0, "skipped_both": 0})
        for p in sorted(Path(calv_run, kind).glob("*.json")):
            if not p.stem.isdigit() or side(int(p.stem)) != "hold":
                continue
            kic = int(p.stem)
            seen_hold.add((kind, kic))
            a["jobs"] += 1
            hits = [Path(d, kind, p.name) for d in w15_dirs if Path(d, kind, p.name).exists()]
            if len(hits) != 1:
                problems.append(f"{kind} {kic}: {len(hits)} 1.5 d receipts")
                continue
            r30 = json.loads(p.read_text())
            r15 = json.loads(hits[0].read_text())
            s30, s15 = r30.get("status"), r15.get("status")
            if s30 != "ok" and s15 != "ok":
                a["skipped_both"] += 1
                continue
            if s30 != "ok" or s15 != "ok":
                problems.append(f"{kind} {kic}: skipped on one window only (3.0={s30}, 1.5={s15})")
                continue
            if kind == "inject":
                inj30, inj15 = r30.get("injection") or {}, r15.get("injection") or {}
                if any(k not in inj30 or k not in inj15
                       or not math.isclose(inj30[k], inj15[k], rel_tol=1e-9, abs_tol=1e-12)
                       for k in SAME_INJ):
                    problems.append(f"inject {kic}: different planet")
                    continue
                planted_p = float(inj30["period_days"])
                planted_by_band[_band_key(planted_p)] += 1
            else:
                planted_p = None

            a["ok_both"] += 1
            if kind in curves:
                curves[kind] += 1

            long_rows = rows_for(kind, r30, kois)
            short_rows = rows_for(kind, r15, kois)
            if planted_p is not None:
                for r in long_rows:
                    if r["label"] == "inj_recovered":
                        r["planted_period_days"] = planted_p
                for r in short_rows:
                    if r["label"] == "inj_recovered":
                        r["planted_period_days"] = planted_p

            if kind in ("reflect", "scramble"):
                for r in short_rows:
                    if r["label"] == "null" and r.get("edge_days") is not None:
                        ed = r["edge_days"]
                        gap_diag["all_1p5_null_peaks"]["peaks"] += 1
                        gap_diag["all_1p5_null_peaks"]["transits"] += len(ed)
                        gap_diag["all_1p5_null_peaks"]["within_1p5d"] += sum(x < 1.5 for x in ed)
                        if r["period_days"] < CUT_DAYS:
                            gap_diag["rt_kept_1p5_null_peaks"]["peaks"] += 1
                            gap_diag["rt_kept_1p5_null_peaks"]["transits"] += len(ed)
                            gap_diag["rt_kept_1p5_null_peaks"]["within_1p5d"] += sum(x < 1.5 for x in ed)

            v1 += [dict(r, window="3.0") for r in long_rows]
            rt += routed_rows(short_rows, long_rows)

    if jobs_hold_file:
        expected_hold = {(k, int(kic)) for k, kic in
                         (l.split() for l in Path(jobs_hold_file).read_text().splitlines() if l.strip())}
        missing_in_calv = sorted(expected_hold - seen_hold)
        if missing_in_calv:
            problems.append(f"jobs-hold entries missing from CAL-V hold side: {len(missing_in_calv)} ({missing_in_calv[:5]})")

    for d in gap_diag.values():
        d["share"] = d["within_1p5d"] / d["transits"] if d["transits"] else None

    return {"side": "hold", "rt": rt, "v1": v1, "null_curves": curves, "accounting": acct,
            "planted_by_band": planted_by_band, "w15_null_gap_diag": gap_diag, "problems": problems}


def needs_measuring_hold(rows):
    """All reflected null rows on EITHER window (1.5 d or 3.0 d) with >= MIRROR_MIN_EVENTS events."""
    return [r for r in rows if r["label"] == "null" and r["kind"] == "reflect"
            and r["n_events"] >= MIRROR_MIN_EVENTS]


def _measure_worker(args):
    window, run, kind, kic, peaks = args
    os.environ["COLDWORLDS_WOTAN_WINDOW"] = str(window)
    from src.vetting_noise import _job
    res = _job((run, kind, kic, peaks))
    return [dict(r, window=str(window)) for r in res]


def measure_hold(rows_doc, out, calv_run=CALV_RUN, w15_dirs=W15_HOLD_DIRS, workers=2):
    """Noise-measure every mirrored-eligible reflected row on the hold half on its own window. Resumable."""
    # Union of RT and v1 reflected rows with >= MIRROR_MIN_EVENTS so both RT and v1 baseline are covered
    seen = {}
    for r in needs_measuring_hold(rows_doc["rt"]) + needs_measuring_hold(rows_doc["v1"]):
        seen[(r["kind"], r["kic"], r["pass_number"], r["window"])] = r
    todo = list(seen.values())
    done = json.loads(Path(out).read_text())["rows"] if Path(out).exists() else []
    done = [d for d in done if "error" not in d]
    have = {(d["kind"], d["kic"], d["pass_number"], str(d["window"])) for d in done}
    by_win = {"1.5": {}, "3.0": {}}
    for r in todo:
        w = str(r["window"])
        if (r["kind"], r["kic"], r["pass_number"], w) in have:
            continue
        if w == "3.0":
            run = str(calv_run)
        else:
            run = next(str(d) for d in w15_dirs if Path(d, r["kind"], f"{r['kic']}.json").exists())
        by_win[w].setdefault((run, r["kind"], r["kic"]), []).append(
            {k: r[k] for k in ("label", "kind", "kic", "pass_number", "period_days", "sde", "side")})

    total_curves = sum(len(v) for v in by_win.values())
    print(f"{len(todo)} rows to measure, {len(have)} done, {total_curves} curves to rebuild", flush=True)
    ctx = multiprocessing.get_context("spawn")
    for w in ("1.5", "3.0"):
        jobs = [(w, run, k, kic, ps) for (run, k, kic), ps in by_win[w].items()]
        if not jobs:
            continue
        with ctx.Pool(workers) as pool:
            for res in pool.imap_unordered(_measure_worker, jobs):
                done.extend(res)
                Path(out).write_text(json.dumps({"check": "CAL-39 hold mirrored measurement",
                                                 "rows": done}, indent=1) + "\n")
    Path(out).write_text(json.dumps({"check": "CAL-39 hold mirrored measurement",
                                     "rows": done}, indent=1) + "\n")
    return done


def load_hold_measurements(path):
    out = {}
    if path and Path(path).exists():
        for m in json.loads(Path(path).read_text())["rows"]:
            if "error" not in m:
                out[(m["kind"], m["kic"], m["pass_number"], str(m["window"]))] = m
    return out


def _planted_breakdown(rows, th):
    """Per-band (<300, 300-730, >730, total) distinct injection KIC counts by best decision (main > low > veto)."""
    rank = {"main": 3, "low": 2, "veto": 1}
    by_kic = {}
    for r in rows:
        if r["label"] != "inj_recovered":
            continue
        kic = r["kic"]
        d = decide(r, th)
        bp = r.get("planted_period_days", r["period_days"])
        band = _band_key(bp)
        cur = by_kic.get(kic)
        if cur is None or rank[d] > rank[cur[0]]:
            by_kic[kic] = (d, band)
    out = {}
    for b in ("<300", "300-730", ">730", "total"):
        items = [d for d, band in by_kic.values() if b == "total" or band == b]
        out[b] = {"search_recovered": len(items), "main": items.count("main"),
                  "low": items.count("low"), "veto": items.count("veto")}
    return out


def _null_band_breakdown(peaks):
    """Distinct (kind, kic) non-mirrored noise stars by period band and list (best list per star within band)."""
    rank = {"main": 2, "low": 1}
    out = {}
    for b in ("<300", "300-730", ">730"):
        stars = {}
        for p in peaks:
            if p["class"] != "noise" or _band_key(p["period_days"]) != b:
                continue
            key = (p["kind"], p["kic"])
            cur = stars.get(key)
            if cur is None or rank[p["list"]] > rank[cur]:
                stars[key] = p["list"]
        out[b] = {"main": sum(v == "main" for v in stars.values()),
                  "low": sum(v == "low" for v in stars.values())}
    return out


def _noise_raw(rows, th, curves):
    """Noise counts if DEC-25 mirrored-astrophysics reclassifications were NOT removed (diagnostic)."""
    raw_rows = [dict(r, mirrored_astrophysics=False) for r in rows]
    nz = noise(raw_rows, th, {}, curves)
    return {"main": nz["main"], "low": nz["low"],
            "families": {k: {"main": f["noise_main_stars"], "low": f["noise_low_stars"]}
                         for k, f in nz["accounting"]["families"].items()}}


def _label_stats(rows, th, label):
    rs = [r for r in rows if r["label"] == label]
    ds = [decide(r, th) for r in rs]
    return {"n": len(rs), "veto": ds.count("veto"), "low": ds.count("low"), "main": ds.count("main")}


def _fisher_and_rates(families):
    a, b = families["reflect"], families["scramble"]
    out = {}
    for k, f in families.items():
        c = f["curves"]
        m = f["noise_main_stars"]
        out[k] = {**f, "main_rate": m / c if c else None, "main_upper95": upper95(m, c) if c else None}
    if a["curves"] and b["curves"]:
        p = float(fisher_exact([[a["noise_main_stars"], a["curves"] - a["noise_main_stars"]],
                                [b["noise_main_stars"], b["curves"] - b["noise_main_stars"]]])[1])
        k_tot = a["noise_main_stars"] + b["noise_main_stars"]
        n_tot = a["curves"] + b["curves"]
        if p >= FISHER_P:
            adopted = {"basis": "pooled", "main_stars": k_tot, "curves": n_tot}
        else:
            hi = out["reflect"] if out["reflect"]["main_rate"] >= out["scramble"]["main_rate"] else out["scramble"]
            adopted = {"basis": "higher family (Fisher p < 0.05)", "main_stars": hi["noise_main_stars"],
                       "curves": hi["curves"]}
        adopted["rate"] = adopted["main_stars"] / adopted["curves"]
        adopted["upper95"] = upper95(adopted["main_stars"], adopted["curves"])
        return out, p, adopted
    return out, None, None


def score_hold(rows_doc, measured, rule_path=RULE_PATH, v1_rule_path=V1_RULE, receipt_out=None,
               expected_rule_sha=RULE_SHA256, seal_check=None):
    """Evaluate frozen RT-1 once on the sealed held-out half under CW-CR-003's five frozen criteria."""
    if receipt_out and Path(receipt_out).exists():
        raise FileExistsError(f"Gate C held-out look already written: {receipt_out}")
    rule_sha = _sha256(rule_path)
    if expected_rule_sha and rule_sha != expected_rule_sha:
        raise ValueError(f"rule sha256 mismatch: {rule_sha} != {expected_rule_sha}")

    rt_in = [dict(r) for r in rows_doc["rt"]]
    v1_in = [dict(r) for r in rows_doc["v1"]]
    if any(r["side"] != "hold" for r in rt_in + v1_in):
        raise ValueError("score_hold() was given non-hold rows")

    th_rt = json.loads(Path(rule_path).read_text())["thresholds"]
    th_v1 = json.loads(Path(v1_rule_path).read_text())["thresholds"]
    curves = rows_doc["null_curves"]

    missing = [(r["kind"], r["kic"], r["pass_number"], str(r["window"]))
               for r in needs_measuring_hold(rt_in)
               if (r["kind"], r["kic"], r["pass_number"], str(r["window"])) not in measured]
    if missing:
        raise ValueError(f"unmeasured mirrored-eligible hold rows: {missing[:10]}")

    rt = flag_mirrored(rt_in, measured)
    v1 = flag_mirrored(v1_in, measured)

    nz_rt = noise(rt, th_rt, measured, curves)
    nz_v1 = noise(v1, th_v1, measured, curves)
    nz_unch = noise(rt, th_v1, measured, curves)

    # Enrich survivor peaks with n_events and depth_chi2r from measurements
    for p in nz_rt["accounting"]["peaks"]:
        m = measured.get((p["kind"], p["kic"], p["pass_number"], str(p["window"])))
        p["n_events_measured"] = (m or {}).get("n_events")
        p["depth_chi2r"] = (m or {}).get("depth_chi2r")

    pl_rt = _planted_breakdown(rt, th_rt)
    pl_v1 = _planted_breakdown(v1, th_v1)
    pl_unch = _planted_breakdown(rt, th_v1)

    kn_rt = _label_stats(rt, th_rt, "known")
    kn_v1 = _label_stats(v1, th_v1, "known")
    fp_rt = _label_stats(rt, th_rt, "fp")
    fp_v1 = _label_stats(v1, th_v1, "fp")

    known_loss_frac = Fraction(kn_rt["veto"], kn_rt["n"]) if kn_rt["n"] else None
    known_loss_ok = known_loss_frac is not None and known_loss_frac <= KNOWN_LOSS_MAX

    bars = {
        "noise_main_max": NOISE_MAIN_MAX,
        "noise_low_max": NOISE_LOW_MAX,
        "planted_main_min": pl_v1["total"]["main"] + PLANTED_GAIN_MIN,
        "planted_long_main_min": pl_v1["300-730"]["main"] + PLANTED_LONG_DELTA_MIN,
        "known_loss_max": float(KNOWN_LOSS_MAX),
    }
    checks = {
        "noise_main": nz_rt["main"] <= NOISE_MAIN_MAX,
        "noise_low": nz_rt["low"] <= NOISE_LOW_MAX,
        "planted_main": pl_rt["total"]["main"] >= bars["planted_main_min"],
        "planted_long": pl_rt["300-730"]["main"] >= bars["planted_long_main_min"],
        "known_loss": known_loss_ok,
    }

    problems = list(rows_doc.get("problems", []))
    if seal_check and seal_check.get("problems"):
        problems.extend(seal_check["problems"])

    verdict = "INVALID" if problems else ("PASS" if all(checks.values()) else "FAIL")

    families, fisher_p, adopted = _fisher_and_rates(nz_rt["accounting"]["families"])
    unmeasured_survivors = [p for p in nz_rt["accounting"]["peaks"] if not p["measured"]]
    mirrored_peaks = [p for p in nz_rt["accounting"]["peaks"] if p["class"] == "mirrored"]
    raw_noise = _noise_raw(rt, th_rt, curves)

    # Check whether any KIC appears as noise in both reflect and scramble
    ref_main = set(families["reflect"]["main_kics"])
    scr_main = set(families["scramble"]["main_kics"])
    ref_low = set(families["reflect"]["low_kics"])
    scr_low = set(families["scramble"]["low_kics"])

    res = {
        "check": "DEC-27 Gate C (CW-CR-003)",
        "side": "hold",
        "verdict": verdict,
        "checks": checks,
        "bars": bars,
        "rule_file": str(rule_path),
        "rule_sha256": rule_sha,
        "v1_rule_file": str(v1_rule_path),
        "thresholds": th_rt,
        "v1_thresholds": th_v1,
        "seal_check": seal_check,
        "rt_retuned": {
            "main": nz_rt["main"],
            "low": nz_rt["low"],
            "planted_main": pl_rt["total"]["main"],
            "planted_long_main": pl_rt["300-730"]["main"],
            "known": kn_rt,
            "known_loss": float(known_loss_frac) if known_loss_frac is not None else None,
            "fp": fp_rt,
            "fp_reject": fp_rt["veto"] / fp_rt["n"] if fp_rt["n"] else None,
        },
        "v1_baseline_3p0": {
            "main": nz_v1["main"],
            "low": nz_v1["low"],
            "planted_main": pl_v1["total"]["main"],
            "planted_long_main": pl_v1["300-730"]["main"],
            "known": kn_v1,
            "known_loss": kn_v1["veto"] / kn_v1["n"] if kn_v1["n"] else None,
            "fp": fp_v1,
            "fp_reject": fp_v1["veto"] / fp_v1["n"] if fp_v1["n"] else None,
        },
        "rt_with_v1_thresholds": {
            "main": nz_unch["main"],
            "low": nz_unch["low"],
            "planted_main": pl_unch["total"]["main"],
            "planted_long_main": pl_unch["300-730"]["main"],
        },
        "planted_breakdown": {
            "planted_jobs": rows_doc.get("planted_by_band", {}),
            "rt": pl_rt,
            "v1": pl_v1,
            "rt_with_v1_thresholds": pl_unch,
        },
        "null_curves": curves,
        "null_by_band": _null_band_breakdown(nz_rt["accounting"]["peaks"]),
        "families": families,
        "fisher_p": fisher_p,
        "adopted_noise": adopted,
        "raw_noise_without_mirrored_removal": raw_noise,
        "mirrored_reclassifications": mirrored_peaks,
        "cross_family_overlap": {
            "main_kics_both": sorted(ref_main & scr_main),
            "low_kics_both": sorted(ref_low & scr_low),
        },
        "w15_null_gap_diag": rows_doc.get("w15_null_gap_diag", {}),
        "accounting": rows_doc["accounting"],
        "problems": problems,
        "unmeasured_survivor_peaks": len(unmeasured_survivors),
        "survivors": nz_rt["accounting"]["peaks"],
        "n_rows": {"rt": len(rt), "v1": len(v1)},
    }
    if receipt_out:
        Path(receipt_out).write_text(json.dumps(res, indent=1, default=str) + "\n")
    return res


def render(s):
    r, b, u = s["rt_retuned"], s["v1_baseline_3p0"], s["rt_with_v1_thresholds"]
    bars, chk = s["bars"], s["checks"]
    kn = r["known"]
    kn_pct = f"{100 * r['known_loss']:.2f}%" if r["known_loss"] is not None else "n/a"
    v1_kn = b["known"]
    v1_kn_pct = f"{100 * b['known_loss']:.2f}%" if b["known_loss"] is not None else "n/a"
    L = [
        "# DEC-27 Gate C: One-Shot Held-Out Evaluation of Frozen Rule RT-1 (CW-CR-003)",
        "",
        f"Produced once by `python -m src.gate_c score` on the sealed held-out half (`docs/reports/CALV-W15/hold-seal.json` + R1-W15 hold-side plain receipts, paired against CAL-V at 3.0 d) using frozen rule `{s['rule_file']}` (`sha256 {s['rule_sha256']}`). Pass bar frozen in [CW-CR-003](../../orders/CW-CR-003.md) before any hold receipt was opened.",
        "",
        f"**Held-Out Look Verdict: {s['verdict']}**",
        "",
        "## 1. Frozen Pass Bar Results (CW-CR-003)",
        "",
        "| Criterion | v1 (3.0 d) | RT + v1 th (ref) | **RT + RT-1 (Gate C)** | Frozen Bar | Status |",
        "|---|---:|---:|---:|---:|---|",
        f"| 1. Main-list noise stars | {b['main']} | {u['main']} | **{r['main']}** | <= {bars['noise_main_max']} | {'PASS' if chk['noise_main'] else 'FAIL'} |",
        f"| 2. Low-list noise stars | {b['low']} | {u['low']} | **{r['low']}** | <= {bars['noise_low_max']} | {'PASS' if chk['noise_low'] else 'FAIL'} |",
        f"| 3. Main-list planted recovery | {b['planted_main']} | {u['planted_main']} | **{r['planted_main']}** ({r['planted_main'] - b['planted_main']:+d}) | >= {bars['planted_main_min']} (v1 + 15) | {'PASS' if chk['planted_main'] else 'FAIL'} |",
        f"| 4. 300–730 d main-list planted | {b['planted_long_main']} | {u['planted_long_main']} | **{r['planted_long_main']}** ({r['planted_long_main'] - b['planted_long_main']:+d}) | >= {bars['planted_long_main_min']} (v1 - 2) | {'PASS' if chk['planted_long'] else 'FAIL'} |",
        f"| 5. Confirmed-planet vetting loss | {v1_kn['veto']}/{v1_kn['n']} ({v1_kn_pct}) | — | **{kn['veto']}/{kn['n']} ({kn_pct})** | <= 5.0% exact | {'PASS' if chk['known_loss'] else 'FAIL'} |",
        "",
        "## 2. Strict Paired Reconciliation",
        "",
        "| Kind | CAL-V hold jobs | Paired ok both | Skipped both |",
        "|---|---:|---:|---:|",
    ]
    for kind in KINDS:
        a = s["accounting"].get(kind, {})
        L.append(f"| {kind} | {a.get('jobs', 0)} | {a.get('ok_both', 0)} | {a.get('skipped_both', 0)} |")
    sc = s.get("seal_check")
    if sc:
        L += ["", f"Seal check (`{sc['seal_path']}`, sha256 `{sc['seal_sha256'][:12]}...`): {sc['checked']}/{sc['jobs']} receipts verified, {sc['missing']} missing, {sc['mismatches']} mismatches."]
    L += [f"Accounting problems: {s['problems'] or 'none'}. Unmeasured surviving peaks (counted as noise): {s['unmeasured_survivor_peaks']}.", ""]

    L += [
        "## 3. Required Diagnostics (CW-CR-003 §4)",
        "",
        "### 3.1 Planted-Planet Recovery by Period Band",
        "",
        "| Band | Planted jobs | v1 search | v1 main | RT search | RT main | RT - v1 (main) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    pj = s["planted_breakdown"]["planted_jobs"]
    for band in ("<300", "300-730", "total"):
        n_pl = sum(pj.values()) if band == "total" else pj.get(band, 0)
        pv, pr = s["planted_breakdown"]["v1"][band], s["planted_breakdown"]["rt"][band]
        label = "Total" if band == "total" else f"{band} d"
        L.append(f"| {label} | {n_pl} | {pv['search_recovered']} | {pv['main']} | {pr['search_recovered']} | {pr['main']} | {pr['main'] - pv['main']:+d} |")

    L += [
        "",
        "### 3.2 Null Survivors by Period Band (DEC-25 noise stars, mirrored removed)",
        "",
        "| Period band | Main-list noise stars | Low-list noise stars |",
        "|---|---:|---:|",
    ]
    for band in ("<300", "300-730", ">730"):
        nb = s["null_by_band"][band]
        L.append(f"| {band} d | {nb['main']} | {nb['low']} |")

    L += [
        "",
        "### 3.3 Null Breakdown by Family, Fisher Exact p, and Mirrored Astrophysics",
        "",
        "| Family | Curves | Noise main stars | Noise low stars | Mirrored-only stars | Main rate | 95% upper limit |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for k in ("reflect", "scramble"):
        f = s["families"][k]
        L.append(f"| {k} | {f['curves']} | {f['noise_main_stars']} | {f['noise_low_stars']} | "
                 f"{f['mirrored_only_stars']} | {f['main_rate']:.2e} | {f['main_upper95']:.2e} |")
    ad = s.get("adopted_noise")
    if ad:
        L.append(f"\nFisher exact p (reflect vs scramble main-list rate) = {s['fisher_p']:.3f}; adopted rate ({ad['basis']}): "
                 f"{ad['main_stars']}/{ad['curves']} = {ad['rate']:.2e} (95% upper limit {ad['upper95']:.2e}).")
    raw = s["raw_noise_without_mirrored_removal"]
    L.append(f"Raw noise count if DEC-25 mirrored-astrophysics reclassifications were NOT removed: "
             f"**main = {raw['main']}, low = {raw['low']}** "
             f"(reflect: main {raw['families']['reflect']['main']}, low {raw['families']['reflect']['low']}; "
             f"scramble: main {raw['families']['scramble']['main']}, low {raw['families']['scramble']['low']}).")
    L.append(f"Mirrored-astrophysics peaks reclassified: {len(s['mirrored_reclassifications'])}.")
    ov = s["cross_family_overlap"]
    L.append(f"Cross-family KIC overlap (same KIC as noise in both reflect and scramble): "
             f"main={ov['main_kics_both'] or 'none'}, low={ov['low_kics_both'] or 'none'}.")

    L += ["", "### 3.4 Passing 1.5 d Null Transits Within One Window (1.5 d) of a Data Gap (DEC-27 Diagnostic)", ""]
    gd = s["w15_null_gap_diag"]
    for label, key in (("All 1.5 d null passing peaks (all periods)", "all_1p5_null_peaks"),
                       ("RT-kept 1.5 d null passing peaks (< 300 d)", "rt_kept_1p5_null_peaks")):
        d = gd.get(key, {})
        sh = f"{100 * d['share']:.1f}%" if d.get("share") is not None else "n/a"
        L.append(f"- {label}: **{d.get('within_1p5d', 0)}/{d.get('transits', 0)} ({sh})** transits across {d.get('peaks', 0)} peaks.")

    fp = r["fp"]
    fp_pct = f"{100 * r['fp_reject']:.1f}%" if r["fp_reject"] is not None else "n/a"
    L += ["", "### 3.5 Hold-Side Known False-Positive Rejection", "",
          f"- RT + RT-1: **{fp['veto']}/{fp['n']} ({fp_pct})** rejected (main: {fp['main']}, low: {fp['low']}).",
          f"- v1 (3.0 d): {b['fp']['veto']}/{b['fp']['n']} rejected (main: {b['fp']['main']}, low: {b['fp']['low']}).", ""]

    L += ["## 4. Surviving Null Peaks (RT + RT-1)", "",
          "| Family | KIC | Window | Pass | Period (d) | N_good | List | Events measured | Depth chi2_red | Class |",
          "|---|---|---|---:|---:|---:|---|---:|---:|---|"]
    for p in sorted(s["survivors"], key=lambda p: (p["kind"], p["kic"], p["pass_number"])):
        c = "n/a" if p.get("depth_chi2r") is None else f"{p['depth_chi2r']:.2f}"
        ne = p["n_events_measured"] if p.get("n_events_measured") is not None else "n/a"
        L.append(f"| {p['kind']} | {p['kic']} | {p.get('window', '')} | {p['pass_number']} | {p['period_days']:.1f} | "
                 f"{p['n_good']} | {p['list']} | {ne} | {c} | {p['class']} |")
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("rows")
    r.add_argument("out")
    r.add_argument("--calv-run", default=CALV_RUN)
    r.add_argument("--w15-dirs", nargs="+", default=list(W15_HOLD_DIRS))
    r.add_argument("--koi-csv", default=KOI_CSV)
    r.add_argument("--jobs-hold", default=JOBS_HOLD)

    m = sub.add_parser("measure")
    m.add_argument("rows")
    m.add_argument("out")
    m.add_argument("--calv-run", default=CALV_RUN)
    m.add_argument("--w15-dirs", nargs="+", default=list(W15_HOLD_DIRS))
    m.add_argument("--workers", type=int, default=2)

    s = sub.add_parser("score")
    s.add_argument("rows")
    s.add_argument("measured")
    s.add_argument("out")
    s.add_argument("--md")
    s.add_argument("--rule", default=RULE_PATH)
    s.add_argument("--v1-rule", default=V1_RULE)
    s.add_argument("--hold-dir", default=W15_HOLD_DIRS[0])
    s.add_argument("--seal", default=HOLD_SEAL)

    a = ap.parse_args(argv)
    if a.cmd == "rows":
        doc = build_hold(a.calv_run, tuple(a.w15_dirs), a.koi_csv, a.jobs_hold)
        Path(a.out).write_text(json.dumps(doc, indent=1, default=str) + "\n")
        print(json.dumps({"rt": len(doc["rt"]), "v1": len(doc["v1"]), "null_curves": doc["null_curves"],
                          "accounting": doc["accounting"], "planted_by_band": doc["planted_by_band"],
                          "problems": doc["problems"],
                          "to_measure_rt": len(needs_measuring_hold(doc["rt"])),
                          "to_measure_v1": len(needs_measuring_hold(doc["v1"]))}, indent=1))
    elif a.cmd == "measure":
        doc = json.loads(Path(a.rows).read_text())
        measure_hold(doc, a.out, a.calv_run, tuple(a.w15_dirs), a.workers)
    else:
        doc = json.loads(Path(a.rows).read_text())
        seal_check = verify_seal(a.hold_dir, a.seal) if a.seal else None
        meas = load_hold_measurements(a.measured)
        res = score_hold(doc, meas, a.rule, a.v1_rule, a.out, seal_check=seal_check)
        if a.md:
            Path(a.md).write_text(render(res))
        print(json.dumps({k: res[k] for k in ("verdict", "checks", "bars", "rt_retuned",
                                              "v1_baseline_3p0", "problems")}, indent=1))


if __name__ == "__main__":
    main()
