"""Phase 3D Execution Runner — CW-CR-022 (Q29).

Stage 1: 600-host (3,867-sector) exposure- and template-matched SPOC empirical null calibration
         + 600 stratified SPOC injections (<5 h, 5-10 h, 10-20 h; High-SNR >=12, Mid-SNR 8-<12).
Stage 2 (GATED AUTOMATIC GO): 14-host (90-sector) verified clean-RUWE SPOC science pilot,
         executed ONLY if every Stage 1 acceptance criterion passes (0/600 null survivors,
         >=90% high-SNR, >=70% mid-SNR, 0 unresolved failures).

Zero raw FITS saved to disk — all SPOC _lc.fits and _tp.fits streamed in memory.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from src.phase3a_pilot import (
    BIN_D,
    PHASE3A_THRESHOLDS,
    _read_tess_fits_clean,
    bin_lightcurve,
    enumerate_duotransit_aliases,
    nearest_gap_d,
    scan_sector_for_events,
)
from src.phase3b_vetting import (
    _find_spoc_keys,
    _read_spoc_lc,
    same_detector_common_mode,
    tpf_difference_image_tess,
)
from src.phase3c_calibration import clopper_pearson_upper_95, sha256_file
from src.q20_a1 import compute_red_noise_beta, trapezoid_model

FREEZE_PATH = Path("docs/reports/PHASE-3D/phase3d-execution-freeze-v1.json")
RESULTS_DIR = Path("docs/reports/PHASE-3D/results")

PHASE3D_THRESHOLDS = {
    **PHASE3A_THRESHOLDS,
    "pdc_snr_min": 5.5,
    "sap_pdc_ratio_min": 0.60,
    "sap_pdc_ratio_max": 1.60,
    "ing_frac_max": 0.28,
    "isolated_sector_only": True,
}


def verify_freeze(path: Path) -> tuple[dict[str, Any], str]:
    sha_path = path.with_suffix(".sha256")
    expected = sha_path.read_text(encoding="utf-8").strip().split()[0]
    actual = sha256_file(path)
    if actual != expected:
        raise ValueError(f"Freeze SHA-256 mismatch: expected {expected}, got {actual}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != "coldworlds-phase3d-execution-freeze-v1":
        raise ValueError(f"Unexpected schema: {data.get('schema')}")
    return data, actual


def _retry_find_keys(tid: int, sec: int, attempts: int = 3) -> tuple[str | None, str | None]:
    last_err = None
    for a in range(attempts):
        try:
            return _find_spoc_keys(tid, sec)
        except Exception as e:
            last_err = e
            time.sleep(0.5 * (a + 1))
    raise RuntimeError(f"S3 key lookup failed TIC {tid} S{sec}: {last_err}")


def _retry_read_lc(lc_key: str, attempts: int = 3):
    last_err = None
    for a in range(attempts):
        try:
            return _read_tess_fits_clean(lc_key, "SPOC")
        except Exception as e:
            last_err = e
            time.sleep(0.5 * (a + 1))
    raise RuntimeError(f"S3 LC stream failed {lc_key}: {last_err}")


def _filter_lc_events(evs: list[dict[str, Any]], orig_epoch_bjd: float, thresholds: dict[str, Any]) -> list[dict[str, Any]]:
    if thresholds.get("isolated_sector_only") and len(evs) > 1:
        return []
    orig_btjd = orig_epoch_bjd - 2457000.0 if orig_epoch_bjd > 2400000.0 else orig_epoch_bjd
    ing_max = float(thresholds["ing_frac_max"])
    out = []
    for e in evs:
        if not e.get("passes_two_event_consistency"):
            continue
        if float(e.get("fit_ing_frac", 1.0)) > ing_max:
            continue
        aliases = enumerate_duotransit_aliases(orig_btjd, float(e["epoch_btjd"]))
        if not aliases:
            continue
        out.append({**e, "n_aliases_50_1000d": len(aliases)})
    return out


def _vet_trigger_end2end(tid: int, sec: int, lc_key: str, tp_key: str | None, ev: dict[str, Any], sign: int) -> dict[str, Any]:
    """Run mandatory SPOC TPF localization (psf_fit_failed = CONSERVATIVE SURVIVING) + 30-star common-mode."""
    ep = float(ev["epoch_btjd"])
    dur_d = float(ev["fit_dur_h"]) / 24.0
    if not tp_key:
        # Conservative: missing TPF cannot clear localization rejection -> treat as surviving
        return {"event": ev, "sector": sec, "tpf_status": "missing_tpf", "passes_tpf": True, "common_mode": None, "survives_end2end": True}

    lc_meta = _read_spoc_lc(lc_key)
    tpf = tpf_difference_image_tess(tp_key, ep, dur_d, lc_meta["ra"], lc_meta["dec"], sign=sign, n_mc=30)
    if tpf.get("status") == "measured":
        passes_tpf = bool(
            tpf.get("peak_in_aperture")
            and float(tpf["offset_from_wcs_sigma"]) <= 3.0
            and float(tpf["offset_from_wcs_arcsec"]) <= 10.5
        )
    else:
        # CW-CR-022 binding rule: psf_fit_failed treated CONSERVATIVELY as surviving!
        passes_tpf = True

    if not passes_tpf:
        return {"event": ev, "sector": sec, "tpf": tpf, "passes_tpf": False, "common_mode": None, "survives_end2end": False}

    # Localized survivor -> run 30-star same-detector common-mode check
    cm = same_detector_common_mode(sec, int(lc_meta["camera"]), int(lc_meta["ccd"]), ep, dur_d, tid, sign=sign)
    n_sync = int(cm.get("n_flagged_ge_3sigma", 0))
    cm_pass = n_sync < 3
    return {
        "event": ev,
        "sector": sec,
        "tpf": tpf,
        "passes_tpf": True,
        "common_mode": cm,
        "passes_common_mode": cm_pass,
        "survives_end2end": bool(passes_tpf and cm_pass),
    }


def _run_injection_on_lc(t: np.ndarray, pdc: np.ndarray, sap: np.ndarray | None, inj: dict[str, Any]) -> dict[str, Any]:
    rng = np.random.default_rng(int(inj["seed"]))
    dur_d = float(inj["dur_h"]) / 24.0
    target_snr = float(inj["target_snr"])
    ing_frac = float(inj["ing_frac"])
    tb, pb, _ = bin_lightcurve(t, pdc, sap)
    if len(tb) < 80:
        return {**inj, "status": "too_short", "hit": False}
    med_p = float(np.median(pb))
    sig_b = float(1.4826 * np.median(np.abs(pb / med_p - 1.0)))
    box_n = max(3, int(round(dur_d / BIN_D)))
    # Choose an injection epoch well away from sector edges and gaps
    margin = max(25, box_n + 10)
    cands = [float(x) for x in tb[margin:-margin:8] if nearest_gap_d(tb, float(x)) > max(1.0, 1.2 * dur_d)]
    if not cands:
        cands = [float(x) for x in tb[20:-20:6] if nearest_gap_d(tb, float(x)) > 0.6]
    if not cands or sig_b <= 0:
        return {**inj, "status": "no_window", "hit": False}

    inj_ep = float(rng.choice(cands))
    oot = (np.abs(tb - inj_ep) >= 0.75 * dur_d) & (np.abs(tb - inj_ep) <= 3.0 * dur_d)
    if int(oot.sum()) >= 10:
        fn = pb / float(np.median(pb[oot]))
        coef = np.polyfit(tb[oot] - inj_ep, fn[oot], 1)
        r_oot = fn[oot] - np.polyval(coef, tb[oot] - inj_ep)
        s1 = float(1.4826 * np.median(np.abs(r_oot - np.median(r_oot))))
        beta_loc = compute_red_noise_beta(r_oot, min(box_n, max(2, len(r_oot) // 4)))
        inj_depth = max(target_snr * (beta_loc * s1 / math.sqrt(box_n)), 1e-4)
    else:
        inj_depth = max(target_snr * (sig_b / math.sqrt(box_n)), 1e-4)

    mod = trapezoid_model(t - inj_ep, inj_depth, dur_d, ing_frac)
    pdc_inj = pdc * mod
    sap_inj = (sap * mod) if sap is not None else None
    rec_evs = scan_sector_for_events(t, pdc_inj, sap_inj, dur_d, inj_depth, sign=1, thresholds=PHASE3D_THRESHOLDS)
    # Apply the exact same light-curve filter (epoch 500 d prior so alias check is valid)
    rec_filt = _filter_lc_events(rec_evs, inj_ep - 500.0, PHASE3D_THRESHOLDS)
    hit = any(abs(float(e["epoch_btjd"]) - inj_ep) <= max(dur_d, 0.25) for e in rec_filt)
    return {
        "inj_id": inj["inj_id"],
        "tid": inj["tid"],
        "sector": inj["sector"],
        "duration_stratum": inj["duration_stratum"],
        "snr_stratum": inj["snr_stratum"],
        "dur_h": inj["dur_h"],
        "target_snr": target_snr,
        "inj_depth_ppm": round(inj_depth * 1e6, 1),
        "status": "ok",
        "hit": bool(hit),
    }


def _eval_null_host(nh: dict[str, Any], inj_by_sec: dict[int, list[dict[str, Any]]]) -> dict[str, Any]:
    tid = int(nh["tid"])
    secs = [int(s) for s in nh["sectors"]]
    orig_dur_d = float(nh["orig_dur_h"]) / 24.0
    orig_depth = float(nh["orig_depth_ppm"]) * 1e-6
    orig_epoch_bjd = float(nh["orig_epoch_bjd"])

    sectors_ok = 0
    errors = []
    lc_triggers = []
    vetted = []
    inj_results = []

    for sec in secs:
        try:
            lc_key, tp_key = _retry_find_keys(tid, sec)
            if not lc_key:
                errors.append({"sector": sec, "error": "missing_lc_key"})
                continue
            t, pdc, sap = _retry_read_lc(lc_key)
            sectors_ok += 1
            if len(t) >= 200:
                evs = scan_sector_for_events(t, pdc, sap, orig_dur_d, orig_depth, sign=-1, thresholds=PHASE3D_THRESHOLDS)
                filt = _filter_lc_events(evs, orig_epoch_bjd, PHASE3D_THRESHOLDS)
                # Vet ALL surviving LC triggers across ALL sectors of this host
                for ev in filt:
                    lc_triggers.append({"sector": sec, "ev": ev})
                    v = _vet_trigger_end2end(tid, sec, lc_key, tp_key, ev, sign=-1)
                    vetted.append(v)
            # Run any injections assigned to (tid, sec) on the already-loaded LC
            for inj in inj_by_sec.get(sec, []):
                inj_results.append(_run_injection_on_lc(t, pdc, sap, inj))
        except Exception as e:
            errors.append({"sector": sec, "error": f"{type(e).__name__}: {e}"})

    survives_host = any(v["survives_end2end"] for v in vetted)
    return {
        "tid": tid,
        "matched_template_ctoi": nh["matched_template_ctoi"],
        "n_sectors_expected": len(secs),
        "n_sectors_ok": sectors_ok,
        "errors": errors,
        "n_lc_triggers": len(lc_triggers),
        "vetted_triggers": vetted,
        "survives_end2end": survives_host,
        "injections": inj_results,
    }


def _eval_science_host(sh: dict[str, Any]) -> dict[str, Any]:
    tid = int(sh["tid"])
    secs = [int(s) for s in sh["sectors"]]
    orig_dur_d = float(sh["orig_dur_h"]) / 24.0
    orig_depth = float(sh["orig_depth_ppm"]) * 1e-6
    orig_epoch_bjd = float(sh["orig_epoch_bjd"])
    orig_btjd = orig_epoch_bjd - 2457000.0 if orig_epoch_bjd > 2400000.0 else orig_epoch_bjd

    sectors_ok = 0
    errors = []
    all_raw_lc_events = []
    vetted = []
    for sec in secs:
        try:
            lc_key, tp_key = _retry_find_keys(tid, sec)
            if not lc_key:
                errors.append({"sector": sec, "error": "missing_lc_key"})
                continue
            t, pdc, sap = _retry_read_lc(lc_key)
            sectors_ok += 1
            if len(t) < 200:
                continue
            evs = scan_sector_for_events(t, pdc, sap, orig_dur_d, orig_depth, sign=1, thresholds=PHASE3D_THRESHOLDS)
            for e in evs:
                all_raw_lc_events.append({"sector": sec, "epoch_btjd": e["epoch_btjd"], "snr": e["snr_det2"], "depth_ppm": e["fit_depth_ppm"], "dur_h": e["fit_dur_h"], "ing": e["fit_ing_frac"], "passes_2ev": e["passes_two_event_consistency"]})
            filt = _filter_lc_events(evs, orig_epoch_bjd, PHASE3D_THRESHOLDS)
            for ev in filt:
                v = _vet_trigger_end2end(tid, sec, lc_key, tp_key, ev, sign=1)
                v["aliases_50_1000d"] = enumerate_duotransit_aliases(orig_btjd, float(ev["epoch_btjd"]))
                vetted.append(v)
        except Exception as e:
            errors.append({"sector": sec, "error": f"{type(e).__name__}: {e}"})

    survives = [v for v in vetted if v["survives_end2end"]]
    return {
        "ctoi": sh["ctoi"],
        "tid": tid,
        "tmag": sh["tmag"],
        "dist_pc": sh["dist_pc"],
        "ruwe": sh["ruwe"],
        "ruwe_source": sh["ruwe_source"],
        "orig_epoch_bjd": orig_epoch_bjd,
        "orig_dur_h": sh["orig_dur_h"],
        "orig_depth_ppm": sh["orig_depth_ppm"],
        "n_sectors_expected": len(secs),
        "n_sectors_ok": sectors_ok,
        "errors": errors,
        "n_raw_lc_events": len(all_raw_lc_events),
        "raw_lc_events": all_raw_lc_events[:10],
        "vetted_events": vetted,
        "n_surviving_events": len(survives),
        "survives_end2end": len(survives) > 0,
    }


def _summarize_injections(injs: list[dict[str, Any]]) -> dict[str, Any]:
    def _stat(sub):
        n = len(sub)
        h = sum(1 for x in sub if x.get("hit"))
        return {"hits": h, "total": n, "rate": round(h / n, 4) if n else 0.0}

    return {
        "overall": _stat(injs),
        "by_snr": {
            "high_ge_12": _stat([x for x in injs if x["snr_stratum"] == "high_ge_12"]),
            "mid_8_to_12": _stat([x for x in injs if x["snr_stratum"] == "mid_8_to_12"]),
        },
        "by_duration": {
            "lt_5h": _stat([x for x in injs if x["duration_stratum"] == "lt_5h"]),
            "5_to_10h": _stat([x for x in injs if x["duration_stratum"] == "5_to_10h"]),
            "10_to_20h": _stat([x for x in injs if x["duration_stratum"] == "10_to_20h"]),
        },
        "duration_10_to_20h_by_snr": {
            "high_ge_12": _stat([x for x in injs if x["duration_stratum"] == "10_to_20h" and x["snr_stratum"] == "high_ge_12"]),
            "mid_8_to_12": _stat([x for x in injs if x["duration_stratum"] == "10_to_20h" and x["snr_stratum"] == "mid_8_to_12"]),
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="Throughput check limit (e.g. 20 hosts); 0 = full Stage 1 (+ gated Stage 2)")
    ap.add_argument("--workers", type=int, default=16)
    args = ap.parse_args()

    freeze, freeze_sha = verify_freeze(FREEZE_PATH)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    null_hosts = freeze["null_hosts"][:args.limit] if args.limit else freeze["null_hosts"]
    # Group injections by (tid, sector)
    inj_map: dict[int, dict[int, list[dict[str, Any]]]] = {}
    for inj in freeze["injections"]:
        inj_map.setdefault(int(inj["tid"]), {}).setdefault(int(inj["sector"]), []).append(inj)

    mode = f"throughput_{args.limit}" if args.limit else "full_stage1"
    tot_secs = sum(len(h["sectors"]) for h in null_hosts)
    print(f"Starting Phase 3D [{mode}]: {len(null_hosts)} null hosts ({tot_secs} SPOC host-sectors), workers={args.workers} | freeze={freeze_sha[:12]}", flush=True)
    t0 = time.monotonic()

    results = []
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(_eval_null_host, nh, inj_map.get(int(nh["tid"]), {})) for nh in null_hosts]
        for i, fut in enumerate(futs, start=1):
            r = fut.result()
            results.append(r)
            if i % 50 == 0 or i == len(futs):
                el = time.monotonic() - t0
                n_lc = sum(x["n_lc_triggers"] for x in results)
                n_sv = sum(1 for x in results if x["survives_end2end"])
                n_er = sum(len(x["errors"]) for x in results)
                print(f"  [{i}/{len(futs)}] elapsed={el:.1f}s | lc_triggers={n_lc} | surviving_hosts={n_sv} | errors={n_er}", flush=True)

    elapsed_s1 = round(time.monotonic() - t0, 2)
    all_injs = [inj for r in results for inj in r["injections"]]
    inj_summary = _summarize_injections(all_injs)

    n_hosts_done = len(results)
    n_secs_done = sum(r["n_sectors_ok"] for r in results)
    n_errors = sum(len(r["errors"]) for r in results)
    n_lc_triggers = sum(r["n_lc_triggers"] for r in results)
    surviving_hosts = [r for r in results if r["survives_end2end"]]
    n_surv = len(surviving_hosts)
    p95 = clopper_pearson_upper_95(n_surv, n_hosts_done)
    n_sci = len(freeze["science_hosts"])
    efa_95 = round(n_sci * p95, 5)

    if args.limit:
        proj_min = round((elapsed_s1 / max(n_secs_done, 1)) * 3867 / 60.0, 2)
        out_tp = {
            "mode": mode,
            "freeze_sha256": freeze_sha,
            "elapsed_s": elapsed_s1,
            "hosts_done": n_hosts_done,
            "sectors_done": n_secs_done,
            "errors": n_errors,
            "lc_triggers": n_lc_triggers,
            "surviving_hosts": n_surv,
            "injections_summary": inj_summary,
            "projected_full_stage1_min": proj_min,
        }
        p_tp = RESULTS_DIR / f"throughput-{args.limit}.json"
        p_tp.write_text(json.dumps(out_tp, indent=2) + "\n", encoding="utf-8")
        print(f"THROUGHPUT CHECK DONE in {elapsed_s1}s ({n_secs_done} secs, {n_errors} errs, {n_surv} surv) -> Projected full Stage 1: ~{proj_min} min (Tier A)", flush=True)
        return 0

    # Full Stage 1 acceptance check (CW-CR-022 §3)
    crit = freeze["stage1_acceptance_criteria"]
    hi_rate = inj_summary["by_snr"]["high_ge_12"]["rate"]
    mid_rate = inj_summary["by_snr"]["mid_8_to_12"]["rate"]
    gates = {
        "null_hosts_600": n_hosts_done == crit["completed_null_hosts_required"],
        "null_sectors_exact": n_secs_done == crit["completed_null_host_sectors_required"],
        "surviving_nulls_0": n_surv <= crit["max_surviving_null_hosts"],
        "injections_600": len(all_injs) == crit["completed_injections_required"],
        "high_snr_ge_90": hi_rate >= crit["high_snr_ge_12_recovery_min"],
        "mid_snr_ge_70": mid_rate >= crit["mid_snr_8_to_12_recovery_min"],
        "zero_unresolved_failures": n_errors == 0,
    }
    stage1_passed = all(gates.values())

    s1_out = {
        "schema": "coldworlds-phase3d-stage1-calibration-v1",
        "authority": "CW-CR-022 (Q29)",
        "freeze_sha256": freeze_sha,
        "run_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "elapsed_s": elapsed_s1,
        "completed_null_hosts": n_hosts_done,
        "completed_null_host_sectors": n_secs_done,
        "unresolved_failures": n_errors,
        "total_lc_triggers_vetted": n_lc_triggers,
        "surviving_null_hosts": n_surv,
        "p95_per_host": round(p95, 6),
        "expected_fa_95_upper_14hosts": efa_95,
        "injections_summary": inj_summary,
        "gates": gates,
        "stage1_passed": stage1_passed,
        "surviving_host_details": surviving_hosts,
        "all_lc_trigger_details": [r for r in results if r["n_lc_triggers"] > 0],
    }
    s1_js = RESULTS_DIR / "stage1-calibration-results.json"
    s1_js.write_text(json.dumps(s1_out, indent=2) + "\n", encoding="utf-8")

    # Stage 1 markdown report
    d10 = inj_summary["duration_10_to_20h_by_snr"]
    md_lines = [
        "# Phase 3D Stage 1 — Exposure- & Template-Matched SPOC Calibration Report (`CW-CR-022`)",
        "",
        f"- **Freeze SHA-256:** `{freeze_sha}` | **Elapsed:** `{elapsed_s1} s` (`{elapsed_s1/60:.2f} min`, Tier A)",
        f"- **Stage 1 Overall Verdict:** **`{'PASS — AUTO-PROCEEDING TO STAGE 2' if stage1_passed else 'FAIL — HALTED BEFORE SCIENCE FITS'}`**",
        "",
        "## Binding Stage 1 Acceptance Table (`CW-CR-022 §3`)",
        "",
        "| Metric | Required | Measured | Status |",
        "|---|---:|---:|---|",
        f"| Independent completed null hosts | `600/600` | `{n_hosts_done}/600` | {'PASS' if gates['null_hosts_600'] else 'FAIL'} |",
        f"| Null SPOC host-sectors (exact window match) | `{crit['completed_null_host_sectors_required']}` | `{n_secs_done}` | {'PASS' if gates['null_sectors_exact'] else 'FAIL'} |",
        f"| Surviving null hosts (end-to-end LC+TPF+CM) | **`0/600`** | **`{n_surv}/600`** (`E[N_FA]_95 = {efa_95}`) | {'**PASS**' if gates['surviving_nulls_0'] else '**FAIL**'} |",
        f"| Completed stratified injections | `600/600` | `{len(all_injs)}/600` | {'PASS' if gates['injections_600'] else 'FAIL'} |",
        f"| High-SNR (`>=12`) recovery | `>=90.0%` | `{inj_summary['by_snr']['high_ge_12']['hits']}/{inj_summary['by_snr']['high_ge_12']['total']} ({hi_rate*100:.1f}%)` | {'PASS' if gates['high_snr_ge_90'] else 'FAIL'} |",
        f"| Mid-SNR (`8–<12`) recovery | `>=70.0%` | `{inj_summary['by_snr']['mid_8_to_12']['hits']}/{inj_summary['by_snr']['mid_8_to_12']['total']} ({mid_rate*100:.1f}%)` | {'PASS' if gates['mid_snr_ge_70'] else 'FAIL'} |",
        f"| Unresolved processing failures | `0` | `{n_errors}` | {'PASS' if gates['zero_unresolved_failures'] else 'FAIL'} |",
        "",
        "## Injection Recovery by Duration Stratum (`10–20 h` Reported Separately)",
        "",
        f"- **`< 5 h`:** `{inj_summary['by_duration']['lt_5h']['hits']}/{inj_summary['by_duration']['lt_5h']['total']} ({inj_summary['by_duration']['lt_5h']['rate']*100:.1f}%)`",
        f"- **`5–10 h`:** `{inj_summary['by_duration']['5_to_10h']['hits']}/{inj_summary['by_duration']['5_to_10h']['total']} ({inj_summary['by_duration']['5_to_10h']['rate']*100:.1f}%)`",
        f"- **`10–20 h` (separate report):** `{inj_summary['by_duration']['10_to_20h']['hits']}/{inj_summary['by_duration']['10_to_20h']['total']} ({inj_summary['by_duration']['10_to_20h']['rate']*100:.1f}%)` — High-SNR: `{d10['high_ge_12']['hits']}/{d10['high_ge_12']['total']} ({d10['high_ge_12']['rate']*100:.1f}%)`, Mid-SNR: `{d10['mid_8_to_12']['hits']}/{d10['mid_8_to_12']['total']} ({d10['mid_8_to_12']['rate']*100:.1f}%)`",
        "",
        f"- **Light-curve triggers vetted end-to-end with SPOC `_tp.fits` + 30-star common-mode:** `{n_lc_triggers}` triggers across `{len(s1_out['all_lc_trigger_details'])}` null hosts -> **`{n_surv}` surviving hosts**.",
    ]
    s1_md = RESULTS_DIR / "stage1-calibration-report.md"
    s1_md.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    (RESULTS_DIR / "stage1-calibration.sha256").write_text(
        f"{sha256_file(s1_js)}  {s1_js.name}\n{sha256_file(s1_md)}  {s1_md.name}\n",
        encoding="utf-8",
    )
    print(f"\nSTAGE 1 COMPLETE in {elapsed_s1}s | PASSED={stage1_passed} | nulls={n_surv}/600 | hi={hi_rate*100:.1f}% | mid={mid_rate*100:.1f}% | errs={n_errors}", flush=True)

    if not stage1_passed:
        print("STAGE 1 FAILED — HALTING BEFORE ANY SCIENCE PHOTOMETRY ACCESS per CW-CR-022 §4.", flush=True)
        return 0

    # STAGE 2: GATED AUTOMATIC GO — 14-host (90-sector) clean-RUWE SPOC science pilot!
    print("\n=== STAGE 1 PASSED ALL GATES — AUTOMATICALLY LAUNCHING STAGE 2 SCIENCE PILOT (14 hosts, 90 SPOC sectors) ===", flush=True)
    t2 = time.monotonic()
    with ThreadPoolExecutor(max_workers=8) as ex:
        sci_rows = list(ex.map(_eval_science_host, freeze["science_hosts"]))
    elapsed_s2 = round(time.monotonic() - t2, 2)
    sci_surv = [r for r in sci_rows if r["survives_end2end"]]
    sci_errs = sum(len(r["errors"]) for r in sci_rows)
    sci_secs = sum(r["n_sectors_ok"] for r in sci_rows)

    s2_out = {
        "schema": "coldworlds-phase3d-stage2-pilot-v1",
        "authority": "CW-CR-022 (Q29 — Gated Auto-Go after Stage 1 PASS)",
        "freeze_sha256": freeze_sha,
        "stage1_results_sha256": sha256_file(s1_js),
        "run_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "elapsed_s": elapsed_s2,
        "n_science_hosts": len(sci_rows),
        "n_science_host_sectors_ok": sci_secs,
        "unresolved_failures": sci_errs,
        "n_surviving_hosts": len(sci_surv),
        "hosts": sci_rows,
    }
    s2_js = RESULTS_DIR / "stage2-pilot-results.json"
    s2_js.write_text(json.dumps(s2_out, indent=2) + "\n", encoding="utf-8")

    s2_lines = [
        "# Phase 3D Stage 2 — Clean-RUWE SPOC Science Pilot Report (`CW-CR-022`)",
        "",
        f"- **Stage 1 Calibration Gate:** **PASSED** (`0/600` nulls, `E[N_FA]_95 = {efa_95}`, High-SNR `{hi_rate*100:.1f}%`, Mid-SNR `{mid_rate*100:.1f}%`)",
        f"- **Science Scope:** `{len(sci_rows)}` verified clean-RUWE (`<= 1.4`) SPOC hosts, `{sci_secs}` strictly post-discovery SPOC host-sectors, `{sci_errs}` errors, elapsed `{elapsed_s2} s`.",
        f"- **End-to-End Surviving Science Hosts:** **`{len(sci_surv)} / {len(sci_rows)}`** *(all remain `planet_candidate: false` pending fresh Independent Science Review)*.",
        "",
        "| CTOI | TIC | Tmag | Dist (pc) | RUWE | Sectors OK | Raw LC Hits | Vetted LC Hits | End-to-End Survivors |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in sci_rows:
        s2_lines.append(
            f"| `{r['ctoi']}` | {r['tid']} | {r['tmag']:.2f} | {r['dist_pc']} | {r['ruwe']} ({r['ruwe_source']}) | "
            f"{r['n_sectors_ok']}/{r['n_sectors_expected']} | {r['n_raw_lc_events']} | {len(r['vetted_events'])} | **{r['n_surviving_events']}** |"
        )
    s2_md = RESULTS_DIR / "stage2-pilot-report.md"
    s2_md.write_text("\n".join(s2_lines) + "\n", encoding="utf-8")
    (RESULTS_DIR / "stage2-pilot.sha256").write_text(
        f"{sha256_file(s2_js)}  {s2_js.name}\n{sha256_file(s2_md)}  {s2_md.name}\n",
        encoding="utf-8",
    )
    print(f"STAGE 2 COMPLETE in {elapsed_s2}s | {len(sci_surv)}/{len(sci_rows)} surviving hosts | {sci_secs} sectors | {sci_errs} errs", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
