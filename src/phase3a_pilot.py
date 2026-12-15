"""CW-CR-016 Phase 3A: Restricted 16-Star Exploratory TESS S56–S86 Revisit Pilot.

Streams TESS SPOC (primary) and QLP (fallback) light curves in memory (zero raw FITS saved),
searches for second transits of 16 audited Class B Year 1–4 bright monotransit TOIs across
their 120 frozen S56–S86 revisit sectors, runs identical polarity-inverted (-1) controls on
every target-sector, and measures completeness via synthetic transit injections.

Usage:
  python -m src.phase3a_pilot build-freeze --out docs/reports/PHASE-3A/freeze-v1.json
  python -m src.phase3a_pilot verify-freeze docs/reports/PHASE-3A/freeze-v1.json
  python -m src.phase3a_pilot run docs/reports/PHASE-3A/freeze-v1.json --out docs/reports/PHASE-3A/results
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from astropy.io import fits
from scipy import ndimage, optimize

from src.archive_stream import open_fits
from src.q20_a1 import compute_red_noise_beta, trapezoid_model
from src.stream_check import list_open_data_keys

REPO = Path(__file__).resolve().parent.parent
BIN_D = 0.0208333333  # 30-min uniform bin for fast, uniform SPOC/QLP matched-filter scan
GAP_THRESHOLD_D = 0.25

PHASE3A_THRESHOLDS = {
    "gap_min_d": 0.5,
    "in_transit_cov_min": 0.80,
    "side_baseline_dur_mult": 1.0,
    "pdc_snr_min": 5.0,
    "sap_snr_min": 3.0,
    "sap_pdc_ratio_min": 0.25,
    "sap_pdc_ratio_max": 3.0,
    "depth_agree_sigma_max": 3.0,
    "depth_agree_floor_frac": 0.15,
    "dur_ratio_max": 1.6,
    "alias_period_min_d": 50.0,
    "alias_period_max_d": 1000.0,
    "injection_high_snr_bar": 0.90,
    "injection_mid_snr_bar": 0.70,
    "wall_cap_seconds": 1800.0,
}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def enumerate_duotransit_aliases(t1_btjd: float, t2_btjd: float, p_min: float = 50.0, p_max: float = 1000.0) -> list[dict[str, Any]]:
    t1 = float(t1_btjd) - 2457000.0 if float(t1_btjd) > 2400000.0 else float(t1_btjd)
    t2 = float(t2_btjd) - 2457000.0 if float(t2_btjd) > 2400000.0 else float(t2_btjd)
    dt = abs(t2 - t1)
    if dt < p_min:
        return []
    n_min = max(1, int(math.ceil(dt / p_max)))
    n_max = int(math.floor(dt / p_min))
    out = []
    for n in range(n_min, n_max + 1):
        p = dt / n
        if p_min - 1e-9 <= p <= p_max + 1e-9:
            out.append({"n": n, "period_d": round(p, 6)})
    return out


def build_freeze(out_path: Path) -> dict[str, Any]:
    """Build and SHA-256-hash docs/reports/PHASE-3A/freeze-v1.json strictly from audited metadata."""
    audit_path = REPO / "docs/reports/TESS-SCOPING/phase3a-17toi-audit.json"
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    class_b = [t for t in audit["targets"] if t["science_class"] == "B"]

    # Resolve exact S3 keys for each Class B target's S56-S86 sectors (SPOC primary, QLP fallback)
    targets_out = []
    total_ts = 0
    for t in class_b:
        tid = int(t["tid"])
        tic16 = f"{tid:016d}"
        tpath = "/".join(tic16[j:j+4] for j in range(0, 16, 4))
        sec_entries = []
        for s in sorted(t["revisit_sectors_s56_plus"]):
            use_spoc = s in t["s56_spoc_sectors"]
            if use_spoc:
                rows = [r["key"] for r in list_open_data_keys(f"tess/public/tid/s{s:04d}/{tpath}/", max_keys=10) if r["key"].endswith("_lc.fits")]
                prod = "SPOC"
            else:
                rows = [r["key"] for r in list_open_data_keys(f"mast/hlsp/qlp/s{s:04d}/{tpath}/", max_keys=10) if r["key"].endswith("_llc.fits")]
                prod = "QLP"
            if rows:
                sec_entries.append({"sector": s, "product": prod, "key": sorted(rows)[0]})
                total_ts += 1
        targets_out.append({
            "toi": t["toi"],
            "tid": tid,
            "tmag": t["tmag"],
            "abs_elat": t["abs_elat"],
            "st_dist_pc": t["st_dist_pc"],
            "orig_epoch_btjd": t["orig_epoch_btjd"],
            "orig_dur_h": t["orig_dur_h"] or 6.0,
            "orig_depth_ppm": t["orig_depth_ppm"] or 1000.0,
            "revisit_products": sec_entries,
        })

    git_sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True, check=True).stdout.strip()
    freeze = {
        "schema": "coldworlds-phase3a-freeze-v1",
        "authority": "CW-CR-016 (Q23 GO for restricted 16-star exploratory Phase 3A pilot)",
        "frozen_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "parent_git_sha": git_sha,
        "seed": 20261215,
        "audit_source_sha256": sha256_file(audit_path),
        "dependency_versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "scipy": __import__("scipy").__version__,
            "astropy": __import__("astropy").__version__,
        },
        "n_targets": len(targets_out),
        "n_target_sectors": total_ts,
        "conditional_yield_forecast": {
            "expected_recoveries": 2.25,
            "priors": {"p_planet": 0.50, "p_revisit_formula": "min(1, 27.4 * N_S56 / 400)", "eps_recovery": 0.85, "p_unresolved": 0.70},
        },
        "controls_and_injections": {
            "polarity_inversion": "Identical scanner + gates run on sign=-1 residuals of all 16 hosts (120 target-sectors).",
            "injections": "4 synthetic transits per host (64 total: 32 high-SNR >=12, 32 mid-SNR 8-12) injected into actual S56-S86 curves.",
            "calibration_note": "Exploratory pilot per CW-CR-016; no discovery-grade claim until 508-null calibration + Science/Captain adjudication.",
        },
        "thresholds": PHASE3A_THRESHOLDS,
        "stopping_rules": {
            "zero_qualifying_recoveries": "HALT Phase 3A expansion; publish completeness and negative results.",
            "one_or_more_qualifying_recoveries": "Proceed to full 508-null calibration, quantitative PRF localization, same-detector 30-star veto, and Science/Captain adjudication before any CTOI expansion.",
        },
        "targets": targets_out,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(freeze, indent=2) + "\n", encoding="utf-8")
    sha = sha256_file(out_path)
    out_path.with_suffix(".sha256").write_text(f"{sha}  {out_path.name}\n", encoding="utf-8")
    return {"path": str(out_path), "sha256": sha, "n_targets": len(targets_out), "n_target_sectors": total_ts}


def verify_freeze(freeze_path: Path) -> tuple[dict[str, Any], str]:
    sha_path = freeze_path.with_suffix(".sha256")
    expected = sha_path.read_text(encoding="utf-8").strip().split()[0]
    actual = sha256_file(freeze_path)
    if actual != expected:
        raise ValueError(f"Freeze SHA-256 mismatch: expected {expected}, got {actual}")
    data = json.loads(freeze_path.read_text(encoding="utf-8"))
    if data.get("schema") != "coldworlds-phase3a-freeze-v1":
        raise ValueError(f"Unexpected schema: {data.get('schema')}")
    return data, actual


# ---------------------------------------------------------------------------
# Pure numerical binning, two-detrender scanning, forensics & trapezoid fit
# ---------------------------------------------------------------------------


def bin_lightcurve(t: np.ndarray, pdc: np.ndarray, sap: np.ndarray | None, bin_d: float = BIN_D) -> tuple[np.ndarray, np.ndarray, np.ndarray | None]:
    """Uniformly bin finite QUALITY==0 cadences to 30-min cadence for fast matched-filter scanning."""
    if len(t) == 0:
        return np.array([]), np.array([]), None
    order = np.argsort(t)
    t, pdc = t[order], pdc[order]
    sap = sap[order] if sap is not None else None
    t0 = float(t[0])
    idx = np.floor((t - t0) / bin_d).astype(int)
    uniq, inv = np.unique(idx, return_inverse=True)
    counts = np.bincount(inv)
    tb = np.bincount(inv, weights=t) / counts
    pb = np.bincount(inv, weights=pdc) / counts
    sb = (np.bincount(inv, weights=sap) / counts) if sap is not None else None
    return tb, pb, sb


def nearest_gap_d(t_clean: np.ndarray, epoch: float) -> float:
    if len(t_clean) < 2:
        return 0.0
    diffs = np.diff(t_clean)
    gidx = np.where(diffs > GAP_THRESHOLD_D)[0]
    edges = np.concatenate([[t_clean[0], t_clean[-1]], t_clean[gidx], t_clean[gidx + 1]]) if len(gidx) else np.array([t_clean[0], t_clean[-1]])
    return float(np.min(np.abs(edges - epoch)))


def scan_sector_for_events(
    t_btjd: np.ndarray,
    pdc: np.ndarray,
    sap: np.ndarray | None,
    orig_dur_d: float,
    orig_depth: float,
    sign: int = 1,
    thresholds: dict[str, Any] = PHASE3A_THRESHOLDS,
    seed: int = 20261215,
) -> list[dict[str, Any]]:
    """Scan one sector (already QUALITY==0 finite) for isolated transits matching orig_dur_d & orig_depth."""
    if len(t_btjd) < 30:
        return []
    tb, pb, sb = bin_lightcurve(t_btjd, pdc, sap)
    if len(tb) < 20:
        return []

    med_p = float(np.median(pb))
    if not (med_p > 0 and math.isfinite(med_p)):
        return []
    fn = pb / med_p
    # Detrender 1: rolling median filter of width max(3.5 * dur, 1.5 d)
    win_bins = max(9, int(round(max(3.5 * orig_dur_d, 1.5) / BIN_D)) | 1)
    trend = ndimage.median_filter(fn, size=min(win_bins, len(fn)), mode="nearest")
    resid = sign * (trend - fn)  # positive = dip (for sign=+1) or brightening (for sign=-1)

    sig_glob = float(1.4826 * np.median(np.abs(resid - np.median(resid))))
    if not (sig_glob > 0 and math.isfinite(sig_glob)):
        return []

    # Fast box-car scan at orig_dur_d
    box_n = max(3, int(round(orig_dur_d / BIN_D)))
    kernel = np.ones(box_n) / box_n
    conv = np.convolve(resid, kernel, mode="same")
    raw_snr = conv / (sig_glob / math.sqrt(box_n))

    # Candidate peaks above 4.0 white-noise SNR (separated by >= 2 * orig_dur_d)
    cand_indices = np.where(raw_snr >= 4.0)[0]
    if len(cand_indices) == 0:
        return []

    # Greedy peak selection
    order = cand_indices[np.argsort(raw_snr[cand_indices])[::-1]]
    picked_epochs = []
    min_sep = max(2.0 * orig_dur_d, 1.0)
    for i in order:
        ep = float(tb[i])
        if all(abs(ep - pe) >= min_sep for pe in picked_epochs):
            picked_epochs.append(ep)
        if len(picked_epochs) >= 5:
            break

    # Evaluate full CW-CR-013 + Science gates on each candidate peak
    events = []
    for ep in picked_epochs:
        gap = nearest_gap_d(tb, ep)
        if gap <= float(thresholds["gap_min_d"]):
            continue

        in_m = np.abs(tb - ep) <= 0.5 * orig_dur_d
        n_in = int(in_m.sum())
        cov = min(1.0, n_in / max(1.0, orig_dur_d / BIN_D))
        if cov < float(thresholds["in_transit_cov_min"]) or n_in < 3:
            continue

        # Side baselines (>= 1 duration on each side)
        b_left = (tb >= ep - 3.0 * orig_dur_d) & (tb <= ep - 0.75 * orig_dur_d)
        b_right = (tb >= ep + 0.75 * orig_dur_d) & (tb <= ep + 3.0 * orig_dur_d)
        if int(b_left.sum()) < max(3, int(0.5 * orig_dur_d / BIN_D)) or int(b_right.sum()) < max(3, int(0.5 * orig_dur_d / BIN_D)):
            continue
        oot_m = b_left | b_right

        # Detrender 1 (rolling median) red-noise SNR
        d_det1 = float(np.mean(resid[in_m]))
        r_oot1 = resid[oot_m]
        sig1_1 = float(1.4826 * np.median(np.abs(r_oot1 - np.median(r_oot1))))
        beta1 = compute_red_noise_beta(r_oot1, min(box_n, max(2, len(r_oot1) // 4)))
        err1 = beta1 * sig1_1 / math.sqrt(n_in) if sig1_1 > 0 else float("nan")
        snr_det1 = d_det1 / err1 if (err1 > 0 and math.isfinite(err1)) else float("nan")

        # Detrender 2 (independent local linear fit) red-noise SNR
        coef = np.polyfit(tb[oot_m] - ep, fn[oot_m], 1)
        base_in = np.polyval(coef, tb[in_m] - ep)
        r_oot2 = fn[oot_m] - np.polyval(coef, tb[oot_m] - ep)
        sig1_2 = float(1.4826 * np.median(np.abs(r_oot2 - np.median(r_oot2))))
        beta2 = compute_red_noise_beta(r_oot2, min(box_n, max(2, len(r_oot2) // 4)))
        d_det2 = float(sign * np.mean(base_in - fn[in_m]))
        err2 = beta2 * sig1_2 / math.sqrt(n_in) if sig1_2 > 0 else float("nan")
        snr_det2 = d_det2 / err2 if (err2 > 0 and math.isfinite(err2)) else float("nan")

        if not (math.isfinite(snr_det1) and snr_det1 >= float(thresholds["pdc_snr_min"])
                and math.isfinite(snr_det2) and snr_det2 >= float(thresholds["pdc_snr_min"])):
            continue

        # Raw SAP consistency
        sap_ok = True
        sap_snr, sap_ratio = None, None
        if sb is not None:
            med_s = float(np.median(sb[oot_m]))
            if med_s > 0 and math.isfinite(med_s):
                sfn = sb / med_s
                scoef = np.polyfit(tb[oot_m] - ep, sfn[oot_m], 1)
                sbase = np.polyval(scoef, tb[in_m] - ep)
                s_oot = sfn[oot_m] - np.polyval(scoef, tb[oot_m] - ep)
                ssig = float(1.4826 * np.median(np.abs(s_oot - np.median(s_oot))))
                sbeta = compute_red_noise_beta(s_oot, min(box_n, max(2, len(s_oot) // 4)))
                sd = float(sign * np.mean(sbase - sfn[in_m]))
                serr = sbeta * ssig / math.sqrt(n_in) if ssig > 0 else float("nan")
                sap_snr = sd / serr if (serr > 0 and math.isfinite(serr)) else float("nan")
                sap_ratio = sd / d_det2 if d_det2 != 0 else float("nan")
                if not (math.isfinite(sap_snr) and sap_snr >= float(thresholds["sap_snr_min"])
                        and math.isfinite(sap_ratio)
                        and float(thresholds["sap_pdc_ratio_min"]) <= sap_ratio <= float(thresholds["sap_pdc_ratio_max"])):
                    sap_ok = False
        if not sap_ok:
            continue

        # Independent trapezoid fit on local detrended flux
        win_m = np.abs(tb - ep) <= max(2.5 * orig_dur_d, 0.75)
        dt_w = tb[win_m] - ep
        y_w = 1.0 - sign * (np.polyval(coef, dt_w) - fn[win_m])
        sig_eff = max(sig1_2 * beta2, 1e-6)

        def _res(p):
            return (y_w - trapezoid_model(dt_w - p[3], p[0], p[1], p[2])) / sig_eff

        lo = [1e-5, max(0.04, 0.25 * orig_dur_d), 0.02, -0.5 * orig_dur_d]
        hi = [0.5, 3.0 * orig_dur_d, 0.48, 0.5 * orig_dur_d]
        p0 = [max(d_det2, 5e-5), orig_dur_d, 0.15, 0.0]
        try:
            sol = optimize.least_squares(_res, p0, bounds=(lo, hi), max_nfev=200)
            fit_depth, fit_dur, fit_ing, fit_dt0 = [float(x) for x in sol.x]
        except Exception:
            continue

        # Two-event consistency with original TOI event
        dur_ratio = max(fit_dur, orig_dur_d) / min(fit_dur, orig_dur_d)
        floor = float(thresholds["depth_agree_floor_frac"]) * orig_depth
        z_depth = abs(fit_depth - orig_depth) / math.sqrt(err2 ** 2 + floor ** 2)
        consistent = (dur_ratio <= float(thresholds["dur_ratio_max"])) and (z_depth <= float(thresholds["depth_agree_sigma_max"]))

        events.append({
            "epoch_btjd": round(ep + fit_dt0, 6),
            "sign": sign,
            "gap_d": round(gap, 3),
            "coverage_frac": round(cov, 3),
            "depth_det1_ppm": round(d_det1 * 1e6, 1),
            "snr_det1": round(snr_det1, 2),
            "depth_det2_ppm": round(d_det2 * 1e6, 1),
            "snr_det2": round(snr_det2, 2),
            "red_noise_beta": round(beta2, 2),
            "sap_snr": round(sap_snr, 2) if sap_snr is not None and math.isfinite(sap_snr) else None,
            "sap_pdc_ratio": round(sap_ratio, 3) if sap_ratio is not None and math.isfinite(sap_ratio) else None,
            "fit_depth_ppm": round(fit_depth * 1e6, 1),
            "fit_dur_h": round(fit_dur * 24.0, 2),
            "fit_ing_frac": round(fit_ing, 3),
            "dur_ratio_vs_orig": round(dur_ratio, 3),
            "z_depth_vs_orig": round(z_depth, 2),
            "passes_two_event_consistency": bool(consistent),
        })
    return events


def _read_tess_fits_clean(key: str, product: str) -> tuple[np.ndarray, np.ndarray, np.ndarray | None]:
    with open_fits(key) as buf:
        with fits.open(buf, memmap=False) as hdul:
            d = hdul[1].data
            t = np.asarray(d["TIME"], float)
            q = np.asarray(d["QUALITY"], int) if "QUALITY" in d.names else np.zeros(len(t), int)
            if product == "SPOC":
                pdc = np.asarray(d["PDCSAP_FLUX"], float)
                sap = np.asarray(d["SAP_FLUX"], float) if "SAP_FLUX" in d.names else None
            else:
                pdc = np.asarray(d["KSPSAP_FLUX"] if "KSPSAP_FLUX" in d.names else d["SAP_FLUX"], float)
                sap = np.asarray(d["SAP_FLUX"], float) if "SAP_FLUX" in d.names else None
            ok = (q == 0) & np.isfinite(t) & np.isfinite(pdc)
            if sap is not None:
                ok = ok & np.isfinite(sap)
            return t[ok], pdc[ok], (sap[ok] if sap is not None else None)


def run_pilot(freeze_path: Path, out_dir: Path) -> dict[str, Any]:
    freeze, freeze_sha = verify_freeze(freeze_path)
    thresholds = freeze["thresholds"]
    rng = np.random.default_rng(int(freeze["seed"]))
    t_start = time.monotonic()
    started_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out_dir.mkdir(parents=True, exist_ok=True)

    targets_results = []
    inj_high_hit, inj_high_tot = 0, 0
    inj_mid_hit, inj_mid_tot = 0, 0
    total_pos_consistent = 0
    total_neg_consistent = 0

    for tgt in freeze["targets"]:
        toi = tgt["toi"]
        tid = int(tgt["tid"])
        orig_ep = float(tgt["orig_epoch_btjd"])
        orig_dur_d = float(tgt["orig_dur_h"]) / 24.0
        orig_depth = float(tgt["orig_depth_ppm"]) * 1e-6

        pos_events = []
        neg_events = []
        sectors_ok = 0
        sectors_err = 0
        inj_done_for_star = 0

        for sp in tgt["revisit_products"]:
            sec, prod, key = int(sp["sector"]), sp["product"], sp["key"]
            try:
                t, pdc, sap = _read_tess_fits_clean(key, prod)
                sectors_ok += 1
            except Exception as e:
                sectors_err += 1
                continue

            # 1. Science scan (sign=+1)
            evs_p = scan_sector_for_events(t, pdc, sap, orig_dur_d, orig_depth, sign=1, thresholds=thresholds)
            for ev in evs_p:
                ev["sector"] = sec
                ev["product"] = prod
                ev["aliases_50_1000d"] = enumerate_duotransit_aliases(orig_ep, ev["epoch_btjd"])
                pos_events.append(ev)

            # 2. Polarity-inverted control (sign=-1) on identical residuals
            evs_n = scan_sector_for_events(t, pdc, sap, orig_dur_d, orig_depth, sign=-1, thresholds=thresholds)
            for ev in evs_n:
                ev["sector"] = sec
                ev["product"] = prod
                neg_events.append(ev)

            # 3. Synthetic injection-recovery (2 per sector up to 4 per host: 2 high-SNR>=12, 2 mid-SNR 8-12)
            if inj_done_for_star < 4 and len(t) > 200:
                tb, pb, _ = bin_lightcurve(t, pdc, sap)
                if len(tb) > 100:
                    med_p = float(np.median(pb))
                    sig_b = float(1.4826 * np.median(np.abs(pb / med_p - 1.0)))
                    box_n = max(3, int(round(orig_dur_d / BIN_D)))
                    for tier in ("high", "mid"):
                        if inj_done_for_star >= 4:
                            break
                        target_snr = 15.0 if tier == "high" else 10.0
                        # Pick an epoch well inside the sector and away from gaps
                        candidates = [float(x) for x in tb[25:-25:10] if nearest_gap_d(tb, float(x)) > 1.5]
                        if not candidates:
                            continue
                        inj_ep = float(rng.choice(candidates))
                        # Use depth = orig_depth scaled if needed to hit target SNR
                        inj_depth = max(target_snr * (sig_b * 1.5 / math.sqrt(box_n)), 1e-4)
                        mod = trapezoid_model(t - inj_ep, inj_depth, orig_dur_d, 0.12)
                        pdc_inj = pdc * mod
                        sap_inj = (sap * mod) if sap is not None else None
                        rec_evs = scan_sector_for_events(t, pdc_inj, sap_inj, orig_dur_d, inj_depth, sign=1, thresholds=thresholds)
                        hit = any(abs(e["epoch_btjd"] - inj_ep) <= orig_dur_d and e["passes_two_event_consistency"] for e in rec_evs)
                        if tier == "high":
                            inj_high_tot += 1
                            inj_high_hit += int(hit)
                        else:
                            inj_mid_tot += 1
                            inj_mid_hit += int(hit)
                        inj_done_for_star += 1

        cons_pos = [e for e in pos_events if e["passes_two_event_consistency"] and e["aliases_50_1000d"]]
        cons_neg = [e for e in neg_events if e["passes_two_event_consistency"]]
        total_pos_consistent += len(cons_pos)
        total_neg_consistent += len(cons_neg)
        print(
            f"  TOI {toi:>7s} (TIC {tid:>10d}): {sectors_ok}/{len(tgt['revisit_products'])} secs | "
            f"consistent_pos={len(cons_pos)} (raw={len(pos_events)}) | consistent_neg={len(cons_neg)}",
            flush=True,
        )
        targets_results.append({
            "toi": toi,
            "tid": tid,
            "tmag": tgt["tmag"],
            "st_dist_pc": tgt["st_dist_pc"],
            "orig_epoch_btjd": orig_ep,
            "orig_dur_h": tgt["orig_dur_h"],
            "orig_depth_ppm": tgt["orig_depth_ppm"],
            "sectors_scanned": sectors_ok,
            "sectors_errored": sectors_err,
            "consistent_positive_events": cons_pos,
            "all_positive_events": pos_events,
            "consistent_inverted_events": cons_neg,
        })

    elapsed = round(time.monotonic() - t_start, 2)
    high_rate = round(inj_high_hit / max(inj_high_tot, 1), 4)
    mid_rate = round(inj_mid_hit / max(inj_mid_tot, 1), 4)
    results = {
        "schema": "coldworlds-phase3a-results-v1",
        "authority": "CW-CR-016",
        "freeze_file": str(freeze_path),
        "freeze_sha256": freeze_sha,
        "started_at_utc": started_utc,
        "finished_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "elapsed_seconds": elapsed,
        "summary": {
            "n_targets": len(targets_results),
            "total_sectors_scanned": sum(t["sectors_scanned"] for t in targets_results),
            "total_sectors_errored": sum(t["sectors_errored"] for t in targets_results),
            "hosts_with_consistent_pos": sum(1 for t in targets_results if t["consistent_positive_events"]),
            "total_consistent_pos_events": total_pos_consistent,
            "hosts_with_consistent_inverted": sum(1 for t in targets_results if t["consistent_inverted_events"]),
            "total_consistent_inverted_events": total_neg_consistent,
            "injection_high_snr_recovery": {"hits": inj_high_hit, "total": inj_high_tot, "rate": high_rate},
            "injection_mid_snr_recovery": {"hits": inj_mid_hit, "total": inj_mid_tot, "rate": mid_rate},
        },
        "targets": targets_results,
    }
    res_path = out_dir / "phase3a-results.json"
    res_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    md_path = out_dir / "phase3a-report.md"
    md_path.write_text(render_report(results), encoding="utf-8")
    (out_dir / "phase3a-receipt.sha256").write_text(
        f"{sha256_file(res_path)}  {res_path.name}\n{sha256_file(md_path)}  {md_path.name}\n",
        encoding="utf-8",
    )
    return results


def render_report(r: dict[str, Any]) -> str:
    s = r["summary"]
    lines = [
        "# CW-CR-016 Phase 3A Exploratory 16-Star TESS `S56–S86` Pilot Report",
        "",
        f"- **Authority:** {r['authority']} (exploratory pilot; **zero discovery-grade claims** pending 508-null calibration & PRF localization)",
        f"- **Freeze:** `{r['freeze_file']}` (SHA-256 `{r['freeze_sha256']}`)",
        f"- **Run:** `{r['started_at_utc']}` → `{r['finished_at_utc']}` (`{r['elapsed_seconds']} s`, `{s['total_sectors_scanned']}` target-sectors scanned, `{s['total_sectors_errored']}` errors)",
        f"- **Headline:** **`{s['hosts_with_consistent_pos']} / {s['n_targets']}`** hosts with consistent positive second-transit events (`{s['total_consistent_pos_events']}` total events) vs **`{s['hosts_with_consistent_inverted']} / {s['n_targets']}`** on identical polarity-inverted (`-1`) controls (`{s['total_consistent_inverted_events']}` events).",
        f"- **Injection Completeness:** High-SNR (`>=12`): **`{s['injection_high_snr_recovery']['hits']}/{s['injection_high_snr_recovery']['total']} ({s['injection_high_snr_recovery']['rate']*100:.1f}%)`**; Mid-SNR (`8–12`): **`{s['injection_mid_snr_recovery']['hits']}/{s['injection_mid_snr_recovery']['total']} ({s['injection_mid_snr_recovery']['rate']*100:.1f}%)`**.",
        "",
        "## Per-Target Summary",
        "",
        "| TOI | TIC | Tmag | Dist (pc) | Sectors | Consistent Pos | Inverted Ctrl | Top Event Details |",
        "|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for t in r["targets"]:
        dist = f"{t['st_dist_pc']:.0f}" if t["st_dist_pc"] else "n/a"
        if t["consistent_positive_events"]:
            top = t["consistent_positive_events"][0]
            det = f"S{top['sector']} ({top['product']}) BTJD {top['epoch_btjd']:.2f}, {top['fit_depth_ppm']:.0f} ppm, {top['fit_dur_h']:.1f} h, SNR {top['snr_det2']} (beta={top['red_noise_beta']}), {len(top['aliases_50_1000d'])} aliases"
        else:
            det = "none"
        lines.append(
            f"| {t['toi']} | {t['tid']} | {t['tmag']:.2f} | {dist} | {t['sectors_scanned']} | "
            f"**{len(t['consistent_positive_events'])}** | {len(t['consistent_inverted_events'])} | {det} |"
        )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_b = sub.add_parser("build-freeze")
    p_b.add_argument("--out", type=Path, default=Path("docs/reports/PHASE-3A/freeze-v1.json"))
    p_v = sub.add_parser("verify-freeze")
    p_v.add_argument("freeze", type=Path)
    p_r = sub.add_parser("run")
    p_r.add_argument("freeze", type=Path)
    p_r.add_argument("--out", type=Path, default=Path("docs/reports/PHASE-3A/results"))
    args = ap.parse_args(argv)
    if args.cmd == "build-freeze":
        print(json.dumps(build_freeze(args.out), indent=2))
        return 0
    if args.cmd == "verify-freeze":
        d, sha = verify_freeze(args.freeze)
        print(f"OK {args.freeze} sha256={sha} targets={d['n_targets']} sectors={d['n_target_sectors']}")
        return 0
    if args.cmd == "run":
        res = run_pilot(args.freeze, args.out)
        print("SUMMARY:", json.dumps(res["summary"], indent=2))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
