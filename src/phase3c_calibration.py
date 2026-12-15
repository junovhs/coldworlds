"""CW-CR-019 Phase 3C: 508-Host Empirical Null Calibration + 500-Injection Completeness Suite for TOI 2298.01.

Implements every binding requirement of CW-CR-019 (Q26):
  - build-freeze:  Freezes 508 independent non-TOI TESS S56 SPOC hosts + 500 injection specs
                   (350 high-SNR >=12, 150 near-threshold mid-SNR 8-12) with SHA-256 on main.
  - verify-freeze: Verifies SHA-256 before any FITS access.
  - run:           Runs a 10-host throughput check (or full 508-host + 500-injection calibration)
                   streaming SPOC FITS in memory (zero raw FITS saved to disk), evaluating the
                   IDENTICAL Phase 3A/3B scanner + vetting gates on both polarity-inverted (-1)
                   empirical nulls and positive (+1) unvetted comparison, plus all 500 injections.

Usage:
  python -m src.phase3c_calibration build-freeze --out docs/reports/PHASE-3C/freeze-v1.json
  python -m src.phase3c_calibration verify-freeze docs/reports/PHASE-3C/freeze-v1.json
  python -m src.phase3c_calibration run docs/reports/PHASE-3C/freeze-v1.json --out docs/reports/PHASE-3C/results [--limit 10]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import platform
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import requests
from scipy import stats

from src.phase3a_pilot import (
    BIN_D,
    PHASE3A_THRESHOLDS,
    _read_tess_fits_clean,
    bin_lightcurve,
    enumerate_duotransit_aliases,
    nearest_gap_d,
    scan_sector_for_events,
)
from src.q20_a1 import trapezoid_model
from src.stream_check import list_open_data_keys

REPO = Path(__file__).resolve().parent.parent
ORIG_DUR_D = 7.6412469 / 24.0
ORIG_DEPTH = 1990.1263914e-6
ORIG_BTJD = 1960.034223

PHASE3C_V2_THRESHOLDS = {
    **PHASE3A_THRESHOLDS,
    "pdc_snr_min": 7.0,
    "sap_pdc_ratio_min": 0.75,
    "sap_pdc_ratio_max": 1.35,
    "ing_frac_max": 0.22,
    "isolated_sector_only": True,
}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def clopper_pearson_upper_95(k: int, n: int) -> float:
    """Exact one-sided 95% Clopper-Pearson upper confidence bound for k successes in n trials."""
    if n <= 0:
        return 1.0
    if k >= n:
        return 1.0
    if k == 0:
        return float(1.0 - (0.05 ** (1.0 / n)))
    return float(stats.beta.ppf(0.95, k + 1, n - k))


def _fetch_known_toi_tids() -> set[int]:
    resp = requests.get(
        "https://exoplanetarchive.ipac.caltech.edu/TAP/sync",
        params={"query": "SELECT DISTINCT tid FROM toi", "format": "csv"},
        timeout=60,
    )
    resp.raise_for_status()
    return {int(r["tid"]) for r in csv.DictReader(io.StringIO(resp.text)) if r.get("tid")}


def build_freeze(
    out_path: Path,
    n_hosts: int = 508,
    n_inj_high: int = 350,
    n_inj_mid: int = 150,
    exclude_freeze: Path | None = None,
    version: str = "v1",
) -> dict[str, Any]:
    """Freeze 508 independent non-TOI TESS S56/S57 SPOC hosts + 500 injection specs on main."""
    known_tids = _fetch_known_toi_tids()
    known_tids.add(229608594)  # exclude TOI 2298.01 itself
    if exclude_freeze is not None and exclude_freeze.is_file():
        prev = json.loads(exclude_freeze.read_text(encoding="utf-8"))
        for h in prev.get("hosts", []):
            known_tids.add(int(h["tid"]))

    # Collect independent S56/S57 SPOC _lc.fits keys strictly disjoint from prior freezes
    prefixes = (
        [
            "tess/public/tid/s0056/0000/0003/",
            "tess/public/tid/s0056/0000/0004/",
            "tess/public/tid/s0057/0000/0001/",
            "tess/public/tid/s0057/0000/0002/",
            "tess/public/tid/s0057/0000/0003/",
            "tess/public/tid/s0057/0000/0004/",
        ]
        if exclude_freeze is not None
        else [
            "tess/public/tid/s0056/0000/0001/",
            "tess/public/tid/s0056/0000/0002/",
            "tess/public/tid/s0056/0000/0003/",
            "tess/public/tid/s0056/0000/0004/",
        ]
    )
    keys_by_tid: dict[int, tuple[int, str]] = {}
    for pfx in prefixes:
        sec = int(pfx.split("/")[3][1:])
        rows = list_open_data_keys(pfx, max_keys=1000)
        for r in rows:
            k = r["key"]
            if not k.endswith("_lc.fits"):
                continue
            fname = k.rsplit("/", 1)[-1]
            parts = fname.split("-")
            if len(parts) < 3:
                continue
            try:
                tid = int(parts[2])
            except ValueError:
                continue
            if tid not in known_tids and tid not in keys_by_tid:
                keys_by_tid[tid] = (sec, k)
        if len(keys_by_tid) >= n_hosts + 100:
            break

    all_tids = sorted(keys_by_tid.keys())
    if len(all_tids) < n_hosts:
        raise RuntimeError(f"Only found {len(all_tids)} disjoint non-TOI SPOC hosts, need {n_hosts}")

    seed = 20261216 if version == "v2" else 20261215
    rng = np.random.default_rng(seed)
    chosen_tids = [int(x) for x in rng.choice(all_tids, size=n_hosts, replace=False)]
    chosen_tids.sort()

    hosts = []
    for idx, tid in enumerate(chosen_tids):
        if idx < n_inj_high:
            inj_tier = "high"
            target_snr = float(rng.uniform(12.5, 22.0))
        elif idx < n_inj_high + n_inj_mid:
            inj_tier = "mid"
            target_snr = float(rng.uniform(8.2, 11.8))
        else:
            inj_tier = None
            target_snr = None
        sec, key = keys_by_tid[tid]
        hosts.append({
            "tid": tid,
            "sector": sec,
            "key": key,
            "injection_tier": inj_tier,
            "injection_target_snr": round(target_snr, 3) if target_snr is not None else None,
            "injection_ing_frac": round(float(rng.uniform(0.05, 0.18)), 3) if inj_tier else None,
        })

    git_sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True, check=True).stdout.strip()
    thresholds = PHASE3C_V2_THRESHOLDS if version == "v2" else PHASE3A_THRESHOLDS
    freeze = {
        "schema": "coldworlds-phase3c-calibration-freeze-v1",
        "version": version,
        "authority": "CW-CR-019 (Q26)" + (" — fresh disjoint held-out v2" if version == "v2" else ""),
        "frozen_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "parent_git_sha": git_sha,
        "seed": seed,
        "excluded_prior_freeze_sha256": sha256_file(exclude_freeze) if exclude_freeze else None,
        "dependency_versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "scipy": __import__("scipy").__version__,
        },
        "reference_target": {
            "toi": "2298.01",
            "tid": 229608594,
            "orig_btjd": ORIG_BTJD,
            "orig_dur_d": ORIG_DUR_D,
            "orig_depth": ORIG_DEPTH,
            "reconciled_p6_d": 146.575544,
            "s83_reconciled_sigma_comb_d": 0.03348,
            "s83_reconciled_residual_sigma": 0.75,
        },
        "n_null_hosts": len(hosts),
        "n_injections_high": n_inj_high,
        "n_injections_mid": n_inj_mid,
        "thresholds": thresholds,
        "acceptance_criteria": {
            "null_max_surviving_hosts": 0,
            "null_upper_95_per_host_at_0": round(clopper_pearson_upper_95(0, n_hosts), 6),
            "expected_fa_16hosts_max": 0.10,
            "inj_high_snr_min_rate": 0.90,
            "inj_mid_snr_min_rate": 0.70,
        },
        "hosts": hosts,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(freeze, indent=2) + "\n", encoding="utf-8")
    sha = sha256_file(out_path)
    out_path.with_suffix(".sha256").write_text(f"{sha}  {out_path.name}\n", encoding="utf-8")
    return {"path": str(out_path), "sha256": sha, "n_null_hosts": len(hosts), "n_injections": n_inj_high + n_inj_mid}


def verify_freeze(freeze_path: Path) -> tuple[dict[str, Any], str]:
    sha_path = freeze_path.with_suffix(".sha256")
    expected = sha_path.read_text(encoding="utf-8").strip().split()[0]
    actual = sha256_file(freeze_path)
    if actual != expected:
        raise ValueError(f"Freeze SHA-256 mismatch: expected {expected}, got {actual}")
    data = json.loads(freeze_path.read_text(encoding="utf-8"))
    if data.get("schema") != "coldworlds-phase3c-calibration-freeze-v1":
        raise ValueError(f"Unexpected schema: {data.get('schema')}")
    return data, actual


def _filter_v2_gates(evs: list[dict[str, Any]], thresholds: dict[str, Any]) -> list[dict[str, Any]]:
    """Apply optional v2 physical transit gates (flat-bottomed ing_frac <= 0.22 + isolated single-peak sector)."""
    if thresholds.get("isolated_sector_only") and len(evs) > 1:
        return []
    ing_max = thresholds.get("ing_frac_max")
    out = []
    for e in evs:
        if not e["passes_two_event_consistency"]:
            continue
        if ing_max is not None and e["fit_ing_frac"] > float(ing_max):
            continue
        if not enumerate_duotransit_aliases(ORIG_BTJD, e["epoch_btjd"]):
            continue
        out.append(e)
    return out


def _eval_one_host(h: dict[str, Any], thresholds: dict[str, Any], seed: int) -> dict[str, Any]:
    tid, key = int(h["tid"]), h["key"]
    try:
        t, pdc, sap = _read_tess_fits_clean(key, "SPOC")
    except Exception as e:
        return {"tid": tid, "status": "error", "error": f"{type(e).__name__}: {e}"}

    if len(t) < 200:
        return {"tid": tid, "status": "too_short"}

    # 1. Polarity-inverted (-1) instrumental/variability null
    evs_neg = scan_sector_for_events(t, pdc, sap, ORIG_DUR_D, ORIG_DEPTH, sign=-1, thresholds=thresholds)
    surv_neg = _filter_v2_gates(evs_neg, thresholds)

    # 2. Positive (+1) unvetted comparison
    evs_pos = scan_sector_for_events(t, pdc, sap, ORIG_DUR_D, ORIG_DEPTH, sign=1, thresholds=thresholds)
    surv_pos = _filter_v2_gates(evs_pos, thresholds)

    # 3. Synthetic injection recovery (if assigned to this host)
    inj_res = None
    if h.get("injection_tier"):
        rng = np.random.default_rng(seed + tid)
        tb, pb, _ = bin_lightcurve(t, pdc, sap)
        if len(tb) > 80:
            med_p = float(np.median(pb))
            sig_b = float(1.4826 * np.median(np.abs(pb / med_p - 1.0)))
            box_n = max(3, int(round(ORIG_DUR_D / BIN_D)))
            cands = [float(x) for x in tb[25:-25:8] if nearest_gap_d(tb, float(x)) > 1.5]
            if cands and sig_b > 0:
                inj_ep = float(rng.choice(cands))
                target_snr = float(h["injection_target_snr"])
                # Estimate local beta at injection epoch so target_snr is true red-noise-adjusted SNR
                oot = (np.abs(tb - inj_ep) >= 0.75 * ORIG_DUR_D) & (np.abs(tb - inj_ep) <= 3.0 * ORIG_DUR_D)
                if int(oot.sum()) >= 10:
                    from src.q20_a1 import compute_red_noise_beta
                    fn = pb / float(np.median(pb[oot]))
                    coef = np.polyfit(tb[oot] - inj_ep, fn[oot], 1)
                    r_oot = fn[oot] - np.polyval(coef, tb[oot] - inj_ep)
                    s1 = float(1.4826 * np.median(np.abs(r_oot - np.median(r_oot))))
                    beta_loc = compute_red_noise_beta(r_oot, min(box_n, max(2, len(r_oot) // 4)))
                    inj_depth = max(target_snr * (beta_loc * s1 / math.sqrt(box_n)), 1e-4)
                else:
                    inj_depth = max(target_snr * (sig_b / math.sqrt(box_n)), 1e-4)
                mod = trapezoid_model(t - inj_ep, inj_depth, ORIG_DUR_D, float(h["injection_ing_frac"]))
                pdc_inj = pdc * mod
                sap_inj = (sap * mod) if sap is not None else None
                rec_evs = scan_sector_for_events(t, pdc_inj, sap_inj, ORIG_DUR_D, inj_depth, sign=1, thresholds=thresholds)
                rec_filt = _filter_v2_gates(rec_evs, thresholds)
                hit = any(abs(e["epoch_btjd"] - inj_ep) <= ORIG_DUR_D for e in rec_filt)
                inj_res = {"tier": h["injection_tier"], "target_snr": target_snr, "inj_depth_ppm": round(inj_depth * 1e6, 1), "hit": bool(hit)}

    return {
        "tid": tid,
        "status": "ok",
        "surv_neg_count": len(surv_neg),
        "surv_neg": surv_neg[:2],
        "surv_pos_count": len(surv_pos),
        "surv_pos": surv_pos[:2],
        "injection": inj_res,
    }


def run_calibration(freeze_path: Path, out_dir: Path, limit: int | None = None, workers: int = 12) -> dict[str, Any]:
    freeze, freeze_sha = verify_freeze(freeze_path)
    thresholds = freeze["thresholds"]
    seed = int(freeze["seed"])
    hosts = freeze["hosts"][:limit] if limit else freeze["hosts"]
    t0 = time.monotonic()
    started_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    done = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for res in ex.map(lambda h: _eval_one_host(h, thresholds, seed), hosts):
            rows.append(res)
            done += 1
            if done % 50 == 0 or done == len(hosts):
                elapsed = time.monotonic() - t0
                n_neg = sum(1 for r in rows if r.get("surv_neg_count", 0) > 0)
                print(f"  [Phase 3C] {done}/{len(hosts)} hosts ({elapsed:.1f}s) | neg_null_survivors={n_neg}", flush=True)

    ok_rows = [r for r in rows if r["status"] == "ok"]
    err_rows = [r for r in rows if r["status"] != "ok"]
    neg_surv = [r for r in ok_rows if r["surv_neg_count"] > 0]
    pos_surv = [r for r in ok_rows if r["surv_pos_count"] > 0]

    inj_hi = [r["injection"] for r in ok_rows if r.get("injection") and r["injection"]["tier"] == "high"]
    inj_mi = [r["injection"] for r in ok_rows if r.get("injection") and r["injection"]["tier"] == "mid"]
    hi_hits = sum(1 for x in inj_hi if x["hit"])
    mi_hits = sum(1 for x in inj_mi if x["hit"])
    hi_rate = round(hi_hits / max(len(inj_hi), 1), 4)
    mi_rate = round(mi_hits / max(len(inj_mi), 1), 4)

    n_ok = len(ok_rows)
    p95_neg = clopper_pearson_upper_95(len(neg_surv), n_ok)
    e_fa_16 = 16.0 * p95_neg

    null_pass = (len(neg_surv) == 0) and (e_fa_16 <= 0.10)
    hi_pass = hi_rate >= 0.90
    mi_pass = mi_rate >= 0.70

    summary = {
        "n_attempted": len(hosts),
        "n_ok": n_ok,
        "n_errors": len(err_rows),
        "elapsed_seconds": round(time.monotonic() - t0, 2),
        "polarity_null_surviving_hosts": len(neg_surv),
        "polarity_null_upper_95_per_host": round(p95_neg, 6),
        "expected_fa_16host_pilot_95": round(e_fa_16, 4),
        "unvetted_positive_surviving_hosts": len(pos_surv),
        "injection_high_snr": {"hits": hi_hits, "total": len(inj_hi), "rate": hi_rate, "pass_ge_90pct": hi_pass},
        "injection_mid_snr": {"hits": mi_hits, "total": len(inj_mi), "rate": mi_rate, "pass_ge_70pct": mi_pass},
        "null_gate_pass": null_pass,
        "all_calibration_gates_pass": bool(null_pass and hi_pass and mi_pass),
    }

    out = {
        "schema": "coldworlds-phase3c-calibration-results-v1",
        "authority": "CW-CR-019 (Q26)",
        "freeze_file": str(freeze_path),
        "freeze_sha256": freeze_sha,
        "started_at_utc": started_utc,
        "finished_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "is_pilot_subset": limit is not None,
        "summary": summary,
        "neg_survivor_details": neg_surv,
        "pos_survivor_details": pos_surv[:20],
        "errors": err_rows[:20],
    }
    ver = freeze.get("version", "v1")
    tag = f"{ver}-pilot{limit}" if limit else f"{ver}-full508"
    res_path = out_dir / f"phase3c-{tag}-results.json"
    res_path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    md_path = out_dir / f"phase3c-{tag}-report.md"
    md_path.write_text(render_report(out), encoding="utf-8")
    (out_dir / f"phase3c-{tag}-receipt.sha256").write_text(
        f"{sha256_file(res_path)}  {res_path.name}\n{sha256_file(md_path)}  {md_path.name}\n",
        encoding="utf-8",
    )
    return out


def render_report(out: dict[str, Any]) -> str:
    s = out["summary"]
    verdict = "ALL CALIBRATION GATES PASSED" if s["all_calibration_gates_pass"] else "CALIBRATION GATE FAILED — HALT PROMOTION PER CW-CR-019 §3"
    lines = [
        "# CW-CR-019 Phase 3C Empirical Null & Injection Calibration Report (`TOI 2298.01`)",
        "",
        f"- **Authority:** {out['authority']} | **Verdict:** **{verdict}**",
        f"- **Freeze:** `{out['freeze_file']}` (SHA-256 `{out['freeze_sha256']}`)",
        f"- **Run:** `{out['started_at_utc']}` → `{out['finished_at_utc']}` (`{s['elapsed_seconds']} s`, `{s['n_ok']}/{s['n_attempted']}` hosts valid, `{s['n_errors']}` errors)",
        "",
        "## Binding Gate Results",
        "",
        "| Calibration Gate | Pre-Registered Bar | Measured Result | Verdict |",
        "|---|---|---|---|",
        f"| **Empirical Nulls (Inverted `-1`)** | `0 / 508` (`E[N_FA]_95 <= 0.10`) | **`{s['polarity_null_surviving_hosts']} / {s['n_ok']}`** (`p_95 = {s['polarity_null_upper_95_per_host']*100:.3f}%`, `E[N_FA]_95 = {s['expected_fa_16host_pilot_95']:.4f}`) | **{'PASS' if s['null_gate_pass'] else 'FAIL'}** |",
        f"| **High-SNR Injections (`>=12`)** | `>= 90.0%` | **`{s['injection_high_snr']['hits']} / {s['injection_high_snr']['total']} ({s['injection_high_snr']['rate']*100:.1f}%)`** | **{'PASS' if s['injection_high_snr']['pass_ge_90pct'] else 'FAIL'}** |",
        f"| **Near-Threshold Injections (`8–12`)** | `>= 70.0%` | **`{s['injection_mid_snr']['hits']} / {s['injection_mid_snr']['total']} ({s['injection_mid_snr']['rate']*100:.1f}%)`** | **{'PASS' if s['injection_mid_snr']['pass_ge_70pct'] else 'FAIL'}** |",
        "",
        f"*(Unvetted positive `+1` comparison on the same `{s['n_ok']}` independent non-TOI stars: `{s['unvetted_positive_surviving_hosts']} / {s['n_ok']}` hosts, which includes any uncatalogued EBs or planets.)*",
    ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_b = sub.add_parser("build-freeze")
    p_b.add_argument("--out", type=Path, default=Path("docs/reports/PHASE-3C/freeze-v1.json"))
    p_b.add_argument("--exclude-freeze", type=Path, default=None)
    p_b.add_argument("--version", default="v1", choices=["v1", "v2"])
    p_v = sub.add_parser("verify-freeze")
    p_v.add_argument("freeze", type=Path)
    p_r = sub.add_parser("run")
    p_r.add_argument("freeze", type=Path)
    p_r.add_argument("--out", type=Path, default=Path("docs/reports/PHASE-3C/results"))
    p_r.add_argument("--limit", type=int, default=None)
    p_r.add_argument("--workers", type=int, default=12)
    args = ap.parse_args(argv)
    if args.cmd == "build-freeze":
        print(json.dumps(build_freeze(args.out, exclude_freeze=args.exclude_freeze, version=args.version), indent=2))
        return 0
    if args.cmd == "verify-freeze":
        d, sha = verify_freeze(args.freeze)
        print(f"OK {args.freeze} sha256={sha} hosts={d['n_null_hosts']} inj={d['n_injections_high']}+{d['n_injections_mid']}")
        return 0
    if args.cmd == "run":
        res = run_calibration(args.freeze, args.out, limit=args.limit, workers=args.workers)
        print("SUMMARY:", json.dumps(res["summary"], indent=2))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
