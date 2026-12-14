"""CW-CR-013 Stage A1: Bounded Tier A elimination study for KIC 7757620, 9286088, 9450647.

Implements every binding requirement of CW-CR-013 §§2–3:
  - build-freeze:   builds docs/reports/Q20-A1/freeze-v1.json + .sha256 strictly from A0 metadata
  - verify-freeze:  checks SHA-256 and schema completeness before any FITS access
  - run:            executes the single-worker, 30-minute-capped archival elimination study,
                    streaming FITS in memory (zero raw FITS saved to disk), using unrounded
                    quantities for all binding gates, preserving stop-on-failure reasons, and
                    never excluding aliases on nondetection or lowering the 3-quarter DIO bar.

Usage:
  python -m src.q20_a1 build-freeze --out docs/reports/Q20-A1/freeze-v1.json
  python -m src.q20_a1 verify-freeze docs/reports/Q20-A1/freeze-v1.json
  python -m src.q20_a1 run docs/reports/Q20-A1/freeze-v1.json --out docs/reports/Q20-A1/results
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import math
import platform
import subprocess
import sys
import time
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from astropy.io import fits
from astropy.time import Time
from scipy import optimize

from src.archive_stream import open_fits

REPO = Path(__file__).resolve().parent.parent
KEPLER_CADENCE_D = 0.020434
KEPLER_PIXEL_ARCSEC = 3.98
BKJD_OFFSET = 2454833.0
BTJD_OFFSET = 2457000.0
BTJD_TO_BKJD = BTJD_OFFSET - BKJD_OFFSET  # +2167.0 days
KEPLER_BASELINE_START_BKJD = 120.0
KEPLER_BASELINE_END_BKJD = 1591.0

# Physical constants (IAU / CODATA)
G_SI = 6.67430e-11
R_SUN_M = 6.957e8
R_JUP_M = 7.1492e7
R_EARTH_M = 6.3781e6
DAY_S = 86400.0

# Binding CW-CR-013 §3 numerical thresholds (evaluated strictly on unrounded floats)
BINDING_THRESHOLDS = {
    "min_clean_in_floor": 5,
    "clean_in_duty_frac": 0.5,
    "cadence_d": KEPLER_CADENCE_D,
    "qflag_frac_max": 0.35,
    "gap_threshold_d": 0.1,
    "gap_min_d": 0.5,
    "pdc_snr_min": 5.0,
    "sap_snr_min": 3.0,
    "sap_pdc_ratio_min": 0.25,
    "sap_pdc_ratio_max": 3.0,
    "skye_coincidence_veto_min": 3,
    "skye_window_d": 0.5,
    "depth_agree_sigma_max": 3.0,
    "depth_agree_floor_frac": 0.10,
    "dur_ratio_max": 1.6,
    "dur_agree_sigma_max": 3.0,
    "dur_circ_lo_mult": 0.35,
    "dur_circ_hi_mult": 1.6,
    "rp_lo_rjup_max": 2.0,
    "sec_over_pri_flag": 0.10,
    "sec_snr_flag": 3.0,
    "odd_even_sigma_flag": 3.0,
    "vshape_ing_frac_flag": 0.40,
    "dio_min_quarters_aggregate": 3,
    "wall_cap_seconds": 1800.0,
    "worker_cap_minutes": 30.0,
    "workers": 1,
}

# Fixed pilot inputs from CW-CR-013 §2 & published docs/reports/TRACK-B/hosts500-audit.json
PILOT_TARGETS = [
    {
        "kic": 7757620,
        "pair_id": "TB-TLS-7757620-p1",
        "pilot_source": "tls",
        "epochs_bkjd": [771.925583, 1288.013295],
        "pilot_duration_d": 0.708499,
        "pilot_depth_ppm": 374.78,
        "koi_name": "K05422.01",
        "koi_period_d": 360.64485255,
        "koi_t0_bkjd": 186.8852982,
        "koi_duration_d": 11.19 / 24.0,
        "a0_catalogue_status": "host_resolved_timing_uncertainty_missing_unresolved",
    },
    {
        "kic": 9286088,
        "pair_id": "TB-NUA-9286088-3-10",
        "pilot_source": "nuance",
        "epochs_bkjd": [895.790816, 1496.514745],
        "pilot_duration_d": 0.877651,
        "pilot_depth_ppm": 543.975,
        "koi_name": "K04318.01",
        "koi_period_d": 14.84429589,
        "koi_t0_bkjd": 136.02096,
        "koi_duration_d": 5.367 / 24.0,
        "a0_catalogue_status": "no_match_in_examined_sources",
    },
    {
        "kic": 9450647,
        "pair_id": "TB-TLS-9450647-p5",
        "pilot_source": "tls",
        "epochs_bkjd": [697.057247, 995.305271],
        "pilot_duration_d": 0.777985,
        "pilot_depth_ppm": 145.61,
        "koi_name": "K00110.01",
        "koi_period_d": 9.94137277,
        "koi_t0_bkjd": 135.43091,
        "koi_duration_d": 2.9125 / 24.0,
        "a0_catalogue_status": "no_match_in_examined_sources",
    },
]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def circular_transit_duration_d(period_d: float, r_star_rsun: float, logg_cgs: float) -> float:
    """Central circular transit duration T14_circ (days) from period, R*, and logg."""
    r_m = r_star_rsun * R_SUN_M
    g_si = (10.0 ** logg_cgs) * 0.01  # cm/s^2 -> m/s^2
    m_kg = g_si * (r_m ** 2) / G_SI
    p_s = period_d * DAY_S
    a_m = (G_SI * m_kg * (p_s ** 2) / (4.0 * math.pi ** 2)) ** (1.0 / 3.0)
    ratio = min(r_m / a_m, 0.999999)
    return (period_d / math.pi) * math.asin(ratio)


def min_clean_in_cadences(duration_d: float) -> int:
    """CW-CR-013 §3.1: max(5, ceil(0.5 * T14 / 0.020434 d))."""
    return max(5, int(math.ceil(0.5 * float(duration_d) / KEPLER_CADENCE_D)))


def compute_red_noise_beta(resid: np.ndarray, bin_n: int) -> float:
    """Pont et al. (2006) red-noise inflation factor beta >= 1.0."""
    r = np.asarray(resid, float)
    r = r[np.isfinite(r)]
    if len(r) < max(8, 2 * bin_n) or bin_n <= 1:
        return 1.0
    sig1 = float(1.4826 * np.median(np.abs(r - np.median(r))))
    if sig1 <= 0 or not math.isfinite(sig1):
        return 1.0
    n_bins = len(r) // bin_n
    if n_bins < 3:
        return 1.0
    binned = r[: n_bins * bin_n].reshape(n_bins, bin_n).mean(axis=1)
    sig_b = float(1.4826 * np.median(np.abs(binned - np.median(binned))))
    expected = sig1 / math.sqrt(bin_n)
    if expected <= 0 or not math.isfinite(sig_b):
        return 1.0
    return float(max(1.0, sig_b / expected))


def enumerate_aliases_and_windows(
    t1: float,
    t2: float,
    duration_d: float,
    tess_sector_intervals_bkjd: dict[int, list[tuple[float, float]]],
    min_period_d: float = 50.0,
    sigma_t_prior_d: float = 0.05,
) -> list[dict[str, Any]]:
    """Enumerate integer submultiple periods P_k = (t2 - t1) / k >= min_period_d and all
    predicted Kepler baseline and TESS archival windows with covariance-propagated timing uncertainty."""
    dt = float(t2) - float(t1)
    k_max = max(1, int(math.floor(dt / min_period_d)))
    aliases = []
    for k in range(1, k_max + 1):
        p = dt / k
        if p < min_period_d - 1e-9:
            continue
        # Additional Kepler baseline epochs (excluding t1 and t2 themselves)
        kepler_extra = []
        n_lo = int(math.ceil((KEPLER_BASELINE_START_BKJD - t1) / p))
        n_hi = int(math.floor((KEPLER_BASELINE_END_BKJD - t1) / p))
        for n in range(n_lo, n_hi + 1):
            if n in (0, k):
                continue
            ep = t1 + n * p
            sig_ep = math.sqrt(sigma_t_prior_d ** 2 + ((ep - t1) / dt) ** 2 * (2.0 * sigma_t_prior_d ** 2))
            half_w = max(1.5 * duration_d, 3.0 * sig_ep + 0.5 * duration_d)
            kepler_extra.append({
                "cycle_n": n,
                "epoch_bkjd": round(ep, 6),
                "sigma_t_prior_d": round(sig_ep, 6),
                "window_half_d": round(half_w, 6),
            })

        # Predicted TESS epochs inside this target's frozen TESS sectors
        tess_hits = []
        for sec, spans in sorted(tess_sector_intervals_bkjd.items()):
            for s_start, s_end in spans:
                m_lo = int(math.ceil((s_start - t1) / p))
                m_hi = int(math.floor((s_end - t1) / p))
                for m in range(m_lo, m_hi + 1):
                    ep = t1 + m * p
                    sig_ep = math.sqrt(sigma_t_prior_d ** 2 + ((ep - t1) / dt) ** 2 * (2.0 * sigma_t_prior_d ** 2))
                    half_w = max(1.5 * duration_d, 3.0 * sig_ep + 0.5 * duration_d)
                    if s_start - half_w <= ep <= s_end + half_w:
                        tess_hits.append({
                            "sector": sec,
                            "cycle_n": m,
                            "epoch_bkjd": round(ep, 6),
                            "epoch_btjd": round(ep - BTJD_TO_BKJD, 6),
                            "sigma_t_prior_d": round(sig_ep, 6),
                            "window_half_d": round(half_w, 6),
                        })
        aliases.append({
            "k": k,
            "period_d": p,
            "kepler_extra_windows": kepler_extra,
            "tess_windows": tess_hits,
        })
    return aliases


def generate_control_epochs(
    epochs_bkjd: list[float],
    koi_period_d: float,
    koi_t0_bkjd: float,
    koi_duration_d: float,
) -> list[dict[str, Any]]:
    """Deterministic, data-blind off-event control epochs at t_j ± 15 d and t_j ± 30 d,
    shifted +5.0 d away from any known KOI transit window."""
    controls = []
    offsets = (-30.0, -15.0, 15.0, 30.0)
    for idx, t0 in enumerate(epochs_bkjd, start=1):
        for off in offsets:
            cand = float(t0) + off
            shifted = False
            for _ in range(5):
                cyc = round((cand - koi_t0_bkjd) / koi_period_d)
                koi_ep = koi_t0_bkjd + cyc * koi_period_d
                if abs(cand - koi_ep) <= max(1.5 * koi_duration_d, 0.5):
                    cand += 5.0
                    shifted = True
                else:
                    break
            controls.append({
                "control_id": f"e{idx}_{'m' if off < 0 else 'p'}{int(abs(off))}d",
                "parent_event_index": idx,
                "nominal_offset_d": off,
                "epoch_bkjd": round(cand, 6),
                "shifted_for_koi": shifted,
            })
    return controls


def load_tess_sector_intervals_bkjd(orbit_csv: Path) -> dict[int, list[tuple[float, float]]]:
    """Load TESS sector [start_bkjd, end_bkjd] spans from HOSTS-META/tess-orbit-times.csv."""
    by_sec: dict[int, list[tuple[float, float]]] = {}
    with orbit_csv.open(encoding="utf-8") as f:
        lines = [ln for ln in f if ln.strip() and not ln.lstrip().startswith("#")]
    for r in csv.DictReader(lines):
        sec = int(r["Sector"])
        t_start = float(Time(r["Start of Orbit"], format="iso", scale="utc").tdb.jd) - BKJD_OFFSET
        t_end = float(Time(r["End of Orbit"], format="iso", scale="utc").tdb.jd) - BKJD_OFFSET
        by_sec.setdefault(sec, []).append((t_start, t_end))
    return by_sec


def build_freeze(out_path: Path) -> dict[str, Any]:
    """Build and SHA-256-hash the complete Stage A1 freeze strictly from committed A0 metadata."""
    a0_dir = REPO / "docs/reports/Q20-A0"
    meta_dir = REPO / "docs/reports/HOSTS-META"
    cat_freeze = a0_dir / "catalogue-freeze-v1.json"
    astro_v2 = a0_dir / "astrometry-receipt-v2.json"
    obs_meta = a0_dir / "obs-metadata-receipt.json"
    dr25_csv = meta_dir / "dr25-stellar-hosts.csv"
    tic_json = meta_dir / "tic-match.json"
    orbit_csv = meta_dir / "tess-orbit-times.csv"

    astro = json.loads(astro_v2.read_text(encoding="utf-8"))
    obs = json.loads(obs_meta.read_text(encoding="utf-8"))
    tic_map = json.loads(tic_json.read_text(encoding="utf-8"))["hosts"]
    dr25_map: dict[int, dict[str, float]] = {}
    with dr25_csv.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            kic = int(r["kepid"])
            if kic in {7757620, 9286088, 9450647}:
                dr25_map[kic] = {
                    "kepmag": float(r["kepmag"]),
                    "radius_rsun": float(r["radius"]),
                    "teff_k": float(r["teff"]),
                    "logg_cgs": float(r["logg"]),
                    "cdpp06_ppm": float(r["rrmscdpp06p0"]),
                    "cdpp12_ppm": float(r["rrmscdpp12p0"]),
                }
    all_tess_intervals = load_tess_sector_intervals_bkjd(orbit_csv)

    git_sha = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True, check=True
    ).stdout.strip()

    targets_out = []
    for pt in PILOT_TARGETS:
        kic = pt["kic"]
        dr25 = dr25_map[kic]
        tic_row = tic_map[str(kic)]
        obs_row = obs["targets"][str(kic)]
        gaia_rec = astro["receipts"][f"gaia_dr4_{kic}"]
        t1, t2 = pt["epochs_bkjd"]
        dt = t2 - t1
        t14_circ_dt = circular_transit_duration_d(dt, dr25["radius_rsun"], dr25["logg_cgs"])

        # Available TESS sectors (SPOC primary, QLP fallback)
        avail_secs = sorted(set(obs_row["tess_spoc_sectors"]) | set(obs_row["tess_qlp_sectors"]))
        sec_spans = {s: all_tess_intervals[s] for s in avail_secs if s in all_tess_intervals}
        aliases = enumerate_aliases_and_windows(t1, t2, pt["pilot_duration_d"], sec_spans)
        controls = generate_control_epochs(
            pt["epochs_bkjd"], pt["koi_period_d"], pt["koi_t0_bkjd"], pt["koi_duration_d"]
        )
        targets_out.append({
            **pt,
            "dt_days": dt,
            "t14_circ_at_dt_d": t14_circ_dt,
            "tic": int(tic_row["tic"]),
            "tmag": float(tic_row["tmag"]),
            "tic_contratio": tic_row["contratio"],
            "gaia_dr4_source_id": str(tic_row["gaia"]),
            "gaia_dr4_cone_state": gaia_rec["state"],
            "gaia_dr4_n_sources_30arcsec": gaia_rec["row_count"],
            "gaia_dr4_nearest_neighbour_arcsec": (
                float(gaia_rec["rows"][1]["sep_arcsec"]) if gaia_rec["rows"] and len(gaia_rec["rows"]) > 1 else None
            ),
            "gaia_dr4_nearest_neighbour_gmag": (
                float(gaia_rec["rows"][1]["phot_g_mean_mag"]) if gaia_rec["rows"] and len(gaia_rec["rows"]) > 1 else None
            ),
            "dr25_stellar": dr25,
            "kepler_lc_keys": obs_row["kepler_lc_keys"],
            "kepler_tpf_keys": obs_row["kepler_tpf_keys"],
            "tess_spoc_keys": obs_row["tess_spoc_keys"],
            "tess_qlp_keys": obs_row["tess_qlp_keys"],
            "matched_off_event_controls": controls,
            "aliases": aliases,
        })

    freeze = {
        "schema": "coldworlds-q20-a1-freeze-v1",
        "authority": "CW-CR-013 §§2–3",
        "frozen_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "code_revision_parent_head": git_sha,
        "exact_command": f"python -m src.q20_a1 run {out_path.as_posix()} --out docs/reports/Q20-A1/results",
        "seed": 20261214,
        "dependency_versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "scipy": __import__("scipy").__version__,
            "astropy": __import__("astropy").__version__,
            "requests": __import__("requests").__version__,
        },
        "time_standard": {
            "primary": "BKJD = BJD_TDB - 2454833.0",
            "tess_conversion": "BKJD = BTJD + 2167.0 (where BTJD = BJD_TDB - 2457000.0)",
        },
        "selection_data_provenance": {
            "already_seen_nonindependent": (
                "Kepler Q0–Q17 PDCSAP/SAP light curves around the 6 fixed pilot epochs were inspected "
                "during HOSTS-500 and the uncertified Track B pilot; they cannot be cited as independent confirmation."
            ),
            "unseen_target_observations": (
                "Kepler per-event Target Pixel Files (TPFs), additional Kepler alias-window epochs, "
                "and archival TESS SPOC/QLP windows are unopened at freeze time and governed strictly by this freeze."
            ),
        },
        "prior_receipt_sha256": {
            "catalogue_freeze_v1": sha256_file(cat_freeze),
            "astrometry_receipt_v2": sha256_file(astro_v2),
            "obs_metadata_receipt": sha256_file(obs_meta),
            "dr25_stellar_hosts_csv": sha256_file(dr25_csv),
            "tess_orbit_times_csv": sha256_file(orbit_csv),
        },
        "control_selection_rule": (
            "For each target event t_j, 4 matched off-event controls at t_j + {-30, -15, +15, +30} d, "
            "shifted +5.0 d away from any known KOI transit window (<= max(1.5*T14_KOI, 0.5 d)), plus "
            "sign-inverted (-1) polarity checks at the exact 6 target epochs."
        ),
        "tess_extraction_and_decision_rule": {
            "product_priority": "SPOC _lc.fits primary; QLP _llc.fits fallback only when SPOC absent for that sector.",
            "quality_cut": "QUALITY == 0 finite cadences only.",
            "local_detrend": "Linear baseline fit over [0.75*T14, 3.0*T14] around predicted epoch; red-noise beta propagated.",
            "dilution": "TIC contratio from HOSTS-META/tic-match.json (factor 1 + contratio; recorded as missing if null).",
            "decision_rule": (
                "Diagnostic only under CW-CR-013 §3.3: adequate coverage requires >= 50% in-window cadence duty cycle; "
                "nondetection NEVER excludes an alias without compliant CW-EO-001 §6 validation."
            ),
        },
        "thresholds": BINDING_THRESHOLDS,
        "output_paths": {
            "results_json": "docs/reports/Q20-A1/results/q20-a1-results.json",
            "report_md": "docs/reports/Q20-A1/results/q20-a1-report.md",
            "receipt_sha256": "docs/reports/Q20-A1/results/q20-a1-receipt.sha256",
        },
        "targets": targets_out,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(freeze, indent=2) + "\n"
    out_path.write_text(text, encoding="utf-8")
    sha = hashlib.sha256(out_path.read_bytes()).hexdigest()
    sha_path = out_path.with_suffix(".sha256")
    sha_path.write_text(f"{sha}  {out_path.name}\n", encoding="utf-8")
    return {"path": str(out_path), "sha256": sha, "sha_path": str(sha_path)}


def verify_freeze(freeze_path: Path) -> tuple[dict[str, Any], str]:
    """Verify freeze JSON against its companion .sha256 file and required schema fields."""
    if not freeze_path.is_file():
        raise FileNotFoundError(f"Freeze file not found: {freeze_path}")
    sha_path = freeze_path.with_suffix(".sha256")
    if not sha_path.is_file():
        raise FileNotFoundError(f"Freeze SHA-256 file not found: {sha_path}")
    expected = sha_path.read_text(encoding="utf-8").strip().split()[0]
    actual = sha256_file(freeze_path)
    if actual != expected:
        raise ValueError(f"Freeze SHA-256 mismatch: expected {expected}, got {actual}")
    data = json.loads(freeze_path.read_text(encoding="utf-8"))
    if data.get("schema") != "coldworlds-q20-a1-freeze-v1":
        raise ValueError(f"Unexpected schema: {data.get('schema')}")
    kics = [int(t["kic"]) for t in data.get("targets", [])]
    if kics != [7757620, 9286088, 9450647]:
        raise ValueError(f"Targets must be exactly [7757620, 9286088, 9450647], got {kics}")
    return data, actual


# ---------------------------------------------------------------------------
# Pure numerical science & forensic primitives (unit-tested on synthetic data)
# ---------------------------------------------------------------------------


def trapezoid_model(dt: np.ndarray, depth: float, duration_d: float, ing_frac: float) -> np.ndarray:
    """5-point Kepler long-cadence integrated symmetric trapezoid transit model."""
    half = max(float(duration_d) / 2.0, 1e-4)
    tau = max(min(float(ing_frac), 0.49), 0.01) * float(duration_d)
    flat = max(half - tau, 0.0)
    offsets = np.linspace(-0.5, 0.5, 5) * KEPLER_CADENCE_D
    ad = np.abs(np.asarray(dt, float)[:, None] + offsets[None, :])
    ramp = max(half - flat, 1e-6)
    frac = np.where(ad <= flat, 1.0, np.where(ad >= half, 0.0, (half - ad) / ramp))
    return 1.0 - float(depth) * frac.mean(axis=1)


def measure_event_forensics(
    time_bkjd: np.ndarray,
    pdc_flux: np.ndarray,
    sap_flux: np.ndarray,
    quality: np.ndarray,
    epoch_bkjd: float,
    duration_d: float,
    sign: int = 1,
    thresholds: dict[str, Any] = BINDING_THRESHOLDS,
) -> dict[str, Any]:
    """Evaluate CW-CR-013 §3.1 single-event forensics using strictly unrounded quantities."""
    t = np.asarray(time_bkjd, float)
    pdc = np.asarray(pdc_flux, float)
    sap = np.asarray(sap_flux, float)
    q = np.asarray(quality, int)

    finite_t = np.isfinite(t)
    t, pdc, sap, q = t[finite_t], pdc[finite_t], sap[finite_t], q[finite_t]
    order = np.argsort(t)
    t, pdc, sap, q = t[order], pdc[order], sap[order], q[order]

    in_mask_all = np.abs(t - epoch_bkjd) <= 0.5 * duration_d
    n_tot_in = int(in_mask_all.sum())
    clean_mask = (q == 0) & np.isfinite(pdc) & np.isfinite(sap)
    in_clean = in_mask_all & clean_mask
    n_clean_in = int(in_clean.sum())
    n_qflag_in = int((in_mask_all & (q != 0)).sum())
    qflag_frac = float(n_qflag_in / n_tot_in) if n_tot_in > 0 else 1.0
    req_clean = min_clean_in_cadences(duration_d)

    # Nearest cadence gap (> 0.1 d) among clean cadences
    t_clean = t[clean_mask]
    if len(t_clean) < 2:
        gap_d = 0.0
    else:
        diffs = np.diff(t_clean)
        gap_idx = np.where(diffs > float(thresholds["gap_threshold_d"]))[0]
        if len(gap_idx) == 0:
            gap_d = float(min(abs(epoch_bkjd - t_clean[0]), abs(t_clean[-1] - epoch_bkjd)))
        else:
            edges = np.concatenate([[t_clean[0], t_clean[-1]], t_clean[gap_idx], t_clean[gap_idx + 1]])
            gap_d = float(np.min(np.abs(edges - epoch_bkjd)))

    # Local linear baseline on clean OOT cadences [0.75*T14, 3.0*T14]
    oot_mask = clean_mask & (np.abs(t - epoch_bkjd) >= 0.75 * duration_d) & (np.abs(t - epoch_bkjd) <= 3.0 * duration_d)
    if int(oot_mask.sum()) < 6 or n_clean_in < 1:
        return {
            "epoch_bkjd": epoch_bkjd,
            "sign": sign,
            "n_tot_in": n_tot_in,
            "n_clean_in": n_clean_in,
            "req_clean_in": req_clean,
            "n_qflag_in": n_qflag_in,
            "qflag_frac": qflag_frac,
            "gap_d": gap_d,
            "pdc_depth": None,
            "pdc_depth_err": None,
            "pdc_snr": None,
            "sap_depth": None,
            "sap_depth_err": None,
            "sap_snr": None,
            "sap_pdc_ratio": None,
            "red_noise_beta": None,
            "pass_binding": False,
            "fail_reasons": ["insufficient_oot_or_in_cadences"],
        }

    def _local_depth(fl: np.ndarray) -> tuple[float, float, float, float]:
        med = float(np.median(fl[oot_mask]))
        if not (med > 0 and math.isfinite(med)):
            return float("nan"), float("nan"), float("nan"), 1.0
        fn = fl / med
        coef = np.polyfit(t[oot_mask] - epoch_bkjd, fn[oot_mask], 1)
        base_in = np.polyval(coef, t[in_clean] - epoch_bkjd)
        resid_oot = fn[oot_mask] - np.polyval(coef, t[oot_mask] - epoch_bkjd)
        sig1 = float(1.4826 * np.median(np.abs(resid_oot - np.median(resid_oot))))
        bin_n = max(1, int(round(duration_d / KEPLER_CADENCE_D)))
        beta = compute_red_noise_beta(resid_oot, min(bin_n, max(2, len(resid_oot) // 4)))
        depth = float(sign * np.mean(base_in - fn[in_clean]))
        err = float(beta * sig1 / math.sqrt(n_clean_in)) if sig1 > 0 else float("nan")
        snr = float(depth / err) if (err > 0 and math.isfinite(err)) else float("nan")
        return depth, err, snr, beta

    pdc_d, pdc_err, pdc_snr, beta_pdc = _local_depth(pdc)
    sap_d, sap_err, sap_snr, _ = _local_depth(sap)
    ratio = float(sap_d / pdc_d) if (math.isfinite(pdc_d) and pdc_d != 0.0 and math.isfinite(sap_d)) else float("nan")

    fails = []
    if n_clean_in < req_clean:
        fails.append("clean_cadences_below_ceil_threshold")
    if qflag_frac > float(thresholds["qflag_frac_max"]):
        fails.append("qflag_frac_exceeds_max")
    if not (gap_d > float(thresholds["gap_min_d"])):
        fails.append("gap_edge_proximity")
    if not (math.isfinite(pdc_d) and pdc_d > 0.0):
        fails.append("pdc_nonpositive_depth")
    if not (math.isfinite(sap_d) and sap_d > 0.0):
        fails.append("sap_nonpositive_depth")
    if not (math.isfinite(pdc_snr) and pdc_snr >= float(thresholds["pdc_snr_min"])):
        fails.append("pdc_snr_below_min")
    if not (math.isfinite(sap_snr) and sap_snr >= float(thresholds["sap_snr_min"])):
        fails.append("sap_snr_below_min")
    if not (
        math.isfinite(ratio)
        and float(thresholds["sap_pdc_ratio_min"]) <= ratio <= float(thresholds["sap_pdc_ratio_max"])
    ):
        fails.append("sap_pdc_ratio_out_of_bounds")

    return {
        "epoch_bkjd": epoch_bkjd,
        "sign": sign,
        "n_tot_in": n_tot_in,
        "n_clean_in": n_clean_in,
        "req_clean_in": req_clean,
        "n_qflag_in": n_qflag_in,
        "qflag_frac": qflag_frac,
        "gap_d": gap_d,
        "pdc_depth": pdc_d,
        "pdc_depth_err": pdc_err,
        "pdc_snr": pdc_snr,
        "sap_depth": sap_d,
        "sap_depth_err": sap_err,
        "sap_snr": sap_snr,
        "sap_pdc_ratio": ratio,
        "red_noise_beta": beta_pdc,
        "pass_binding": len(fails) == 0,
        "fail_reasons": fails,
    }


def fit_single_trapezoid(
    time_bkjd: np.ndarray,
    flux_norm: np.ndarray,
    epoch_bkjd: float,
    dur_init_d: float,
    crowdsap: float | None,
    seed: int = 20261214,
    n_boot: int = 30,
) -> dict[str, Any]:
    """Fit a single isolated event with a 5-point integrated trapezoid, red-noise beta,
    bootstrap uncertainties, V-vs-flat delta-chi2, and CROWDSAP dilution correction."""
    t = np.asarray(time_bkjd, float)
    f = np.asarray(flux_norm, float)
    win = max(2.5 * dur_init_d, 0.75)
    sel = np.isfinite(t) & np.isfinite(f) & (np.abs(t - epoch_bkjd) <= win)
    if int(sel.sum()) < 10:
        return {"status": "insufficient_data"}
    dt = t[sel] - epoch_bkjd
    fl = f[sel]

    oot = np.abs(dt) >= 0.75 * dur_init_d
    if int(oot.sum()) >= 6:
        coef = np.polyfit(dt[oot], fl[oot], 1)
        fl = fl / np.polyval(coef, dt)
        resid_oot = fl[oot] - 1.0
        sig1 = float(1.4826 * np.median(np.abs(resid_oot - np.median(resid_oot))))
        bin_n = max(1, int(round(dur_init_d / KEPLER_CADENCE_D)))
        beta = compute_red_noise_beta(resid_oot, min(bin_n, max(2, len(resid_oot) // 4)))
    else:
        sig1 = float(1.4826 * np.median(np.abs(fl - np.median(fl))))
        beta = 1.0
    if not (sig1 > 0 and math.isfinite(sig1)):
        return {"status": "unmeasurable_noise"}
    sig_eff = sig1 * beta

    in_sel = np.abs(dt) <= 0.4 * dur_init_d
    d0 = max(float(1.0 - np.median(fl[in_sel])) if in_sel.any() else 5e-4, 5e-5)

    def _fit_vec(y: np.ndarray, fixed_ing: float | None = None) -> tuple[np.ndarray, float]:
        if fixed_ing is None:
            def res(p):
                return (y - trapezoid_model(dt - p[3], p[0], p[1], p[2])) / sig_eff
            p0 = [d0, dur_init_d, 0.15, 0.0]
            lo = [1e-6, max(0.05, 0.2 * dur_init_d), 0.02, -0.5 * dur_init_d]
            hi = [0.5, 3.0 * dur_init_d, 0.48, 0.5 * dur_init_d]
            sol = optimize.least_squares(res, p0, bounds=(lo, hi), max_nfev=300)
            return sol.x, float(np.sum(sol.fun ** 2))
        else:
            def res(p):
                return (y - trapezoid_model(dt - p[2], p[0], p[1], fixed_ing)) / sig_eff
            p0 = [d0, dur_init_d, 0.0]
            lo = [1e-6, max(0.05, 0.2 * dur_init_d), -0.5 * dur_init_d]
            hi = [0.5, 3.0 * dur_init_d, 0.5 * dur_init_d]
            sol = optimize.least_squares(res, p0, bounds=(lo, hi), max_nfev=250)
            return np.array([sol.x[0], sol.x[1], fixed_ing, sol.x[2]]), float(np.sum(sol.fun ** 2))

    p_best, chi2_best = _fit_vec(fl)
    _, chi2_v = _fit_vec(fl, fixed_ing=0.48)
    _, chi2_box = _fit_vec(fl, fixed_ing=0.05)
    dchi2_v = chi2_v - chi2_box  # > 0 favors flat-bottomed over V-shaped

    rng = np.random.default_rng(seed)
    mod_best = trapezoid_model(dt - p_best[3], p_best[0], p_best[1], p_best[2])
    boots = []
    for _ in range(n_boot):
        yb = mod_best + rng.normal(0.0, sig_eff, size=len(fl))
        pb, _ = _fit_vec(yb)
        boots.append(pb)
    boots_arr = np.asarray(boots)
    depth_err = float(max(np.std(boots_arr[:, 0], ddof=1), 1e-6))
    dur_err = float(max(np.std(boots_arr[:, 1], ddof=1), 1e-4))
    t0_err = float(max(np.std(boots_arr[:, 3], ddof=1), 1e-4))

    depth_raw = float(p_best[0])
    if crowdsap is not None and 0.05 < float(crowdsap) <= 1.0:
        depth_corr = depth_raw / float(crowdsap)
        depth_corr_err = depth_err / float(crowdsap)
    else:
        depth_corr = None
        depth_corr_err = None

    return {
        "status": "fitted",
        "n_points": int(len(fl)),
        "sig1": sig1,
        "red_noise_beta": beta,
        "depth_raw": depth_raw,
        "depth_raw_err": depth_err,
        "crowdsap": crowdsap,
        "depth_corr": depth_corr,
        "depth_corr_err": depth_corr_err,
        "duration_d": float(p_best[1]),
        "duration_err_d": dur_err,
        "ingress_frac": float(p_best[2]),
        "t0_bkjd": float(epoch_bkjd + p_best[3]),
        "t0_err_d": t0_err,
        "dchi2_v_minus_box": float(dchi2_v),
        "chi2_red": float(chi2_best / max(len(fl) - 4, 1)),
    }


def evaluate_pair_gates(
    ev1_foren: dict[str, Any],
    ev2_foren: dict[str, Any],
    fit1: dict[str, Any],
    fit2: dict[str, Any],
    r_star_rsun: float,
    t14_circ_d: float,
    thresholds: dict[str, Any] = BINDING_THRESHOLDS,
) -> dict[str, Any]:
    """Evaluate CW-CR-013 §3.1–3.2 pair-level binding gates on strictly unrounded values."""
    fails = []
    if not ev1_foren.get("pass_binding"):
        fails.append("event1_forensics_failed:" + ",".join(ev1_foren.get("fail_reasons", [])))
    if not ev2_foren.get("pass_binding"):
        fails.append("event2_forensics_failed:" + ",".join(ev2_foren.get("fail_reasons", [])))
    if fit1.get("status") != "fitted" or fit2.get("status") != "fitted":
        fails.append("trapezoid_fit_failed")
        return {"pass_binding": False, "fail_reasons": fails, "metrics": {}, "flags": []}

    d1 = fit1["depth_corr"] if fit1.get("depth_corr") is not None else fit1["depth_raw"]
    e1 = fit1["depth_corr_err"] if fit1.get("depth_corr_err") is not None else fit1["depth_raw_err"]
    d2 = fit2["depth_corr"] if fit2.get("depth_corr") is not None else fit2["depth_raw"]
    e2 = fit2["depth_corr_err"] if fit2.get("depth_corr_err") is not None else fit2["depth_raw_err"]
    d_mean = 0.5 * (d1 + d2)
    floor = float(thresholds["depth_agree_floor_frac"]) * d_mean
    z_depth = abs(d1 - d2) / math.sqrt(e1 ** 2 + e2 ** 2 + floor ** 2)

    dur1, dur2 = fit1["duration_d"], fit2["duration_d"]
    edur1, edur2 = fit1["duration_err_d"], fit2["duration_err_d"]
    dur_ratio = max(dur1, dur2) / min(dur1, dur2)
    z_dur = abs(dur1 - dur2) / math.sqrt(edur1 ** 2 + edur2 ** 2)
    dur1_circ_ratio = dur1 / t14_circ_d
    dur2_circ_ratio = dur2 / t14_circ_d

    # Companion radius lower bound (3-sigma below weighted mean corrected depth)
    w1, w2 = 1.0 / (e1 ** 2), 1.0 / (e2 ** 2)
    d_wmean = (w1 * d1 + w2 * d2) / (w1 + w2)
    d_werr = 1.0 / math.sqrt(w1 + w2)
    d_lo = max(d_wmean - 3.0 * d_werr, 0.0)
    rp_lo_rjup = (r_star_rsun * R_SUN_M / R_JUP_M) * math.sqrt(d_lo)
    rp_est_rearth = (r_star_rsun * R_SUN_M / R_EARTH_M) * math.sqrt(max(d_wmean, 0.0))

    if z_depth > float(thresholds["depth_agree_sigma_max"]):
        fails.append("corrected_depth_mismatch")
    if dur_ratio > float(thresholds["dur_ratio_max"]):
        fails.append("duration_ratio_exceeds_max")
    if z_dur > float(thresholds["dur_agree_sigma_max"]):
        fails.append("duration_sigma_mismatch")
    lo_m, hi_m = float(thresholds["dur_circ_lo_mult"]), float(thresholds["dur_circ_hi_mult"])
    if not (lo_m <= dur1_circ_ratio <= hi_m and lo_m <= dur2_circ_ratio <= hi_m):
        fails.append("duration_outside_physical_t14_circ_bounds")
    if rp_lo_rjup > float(thresholds["rp_lo_rjup_max"]):
        fails.append("companion_radius_exceeds_2_rjup")

    flags = []
    odd_even_sigma = abs(d1 - d2) / math.sqrt(e1 ** 2 + e2 ** 2)
    if odd_even_sigma > float(thresholds["odd_even_sigma_flag"]):
        flags.append(f"odd_even_raw_sigma={odd_even_sigma:.2f}")
    if fit1["dchi2_v_minus_box"] < 0 or fit2["dchi2_v_minus_box"] < 0:
        flags.append("vshape_preferred_on_at_least_one_event")
    if max(fit1["ingress_frac"], fit2["ingress_frac"]) > float(thresholds["vshape_ing_frac_flag"]):
        flags.append("high_ingress_fraction")

    return {
        "pass_binding": len(fails) == 0,
        "fail_reasons": fails,
        "flags": flags,
        "metrics": {
            "z_depth_with_10pct_floor": z_depth,
            "odd_even_sigma_no_floor": odd_even_sigma,
            "dur_ratio": dur_ratio,
            "z_dur": z_dur,
            "dur1_over_t14_circ": dur1_circ_ratio,
            "dur2_over_t14_circ": dur2_circ_ratio,
            "depth_corr_wmean": d_wmean,
            "depth_corr_werr": d_werr,
            "rp_lo_rjup": rp_lo_rjup,
            "rp_est_rearth": rp_est_rearth,
            "crowdsap_missing": fit1.get("crowdsap") is None or fit2.get("crowdsap") is None,
        },
    }


def measure_tpf_difference_image(
    time_bkjd: np.ndarray,
    flux_cube: np.ndarray,
    quality: np.ndarray,
    epoch_bkjd: float,
    duration_d: float,
    seed: int = 20261214,
    n_mc: int = 40,
) -> dict[str, Any]:
    """Per-event difference-image centroid offset via 2D elliptical Gaussian PSF fit + MC errors.

    Explicitly does NOT compute a 3-quarter aggregate DIO pass (CW-CR-013 §3.2).
    """
    t = np.asarray(time_bkjd, float)
    cube = np.asarray(flux_cube, float)
    q = np.asarray(quality, int)
    ok = (q == 0) & np.isfinite(t) & np.isfinite(cube).any(axis=(1, 2))
    dt = t - epoch_bkjd
    half = max(3.0 * duration_d, 1.0)
    inside = ok & (np.abs(dt) <= 0.45 * duration_d)
    before = ok & (dt <= -0.75 * duration_d) & (dt >= -half)
    after = ok & (dt >= 0.75 * duration_d) & (dt <= half)
    if int(inside.sum()) < 3 or int(before.sum()) < 4 or int(after.sum()) < 4:
        return {"status": "insufficient_cadences", "n_in": int(inside.sum()), "n_before": int(before.sum()), "n_after": int(after.sum())}

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        im_in = np.nanmean(cube[inside], axis=0)
        oot = 0.5 * (np.nanmean(cube[before], axis=0) + np.nanmean(cube[after], axis=0))
        resid = np.concatenate([cube[before] - np.nanmean(cube[before], axis=0),
                                cube[after] - np.nanmean(cube[after], axis=0)], axis=0)
        sig = 1.4826 * np.nanmedian(np.abs(resid - np.nanmedian(resid, axis=0)), axis=0)

    diff = oot - im_in
    var = (sig ** 2) * (1.0 / int(inside.sum()) + 1.0 / int((before | after).sum()))
    ny, nx = diff.shape
    yy, xx = np.mgrid[0:ny, 0:nx]
    # Locate brightest pixel in OOT image
    oot_safe = np.where(np.isfinite(oot), oot, -np.inf)
    r0, c0 = np.unravel_index(int(np.argmax(oot_safe)), oot.shape)
    fit_mask = ((xx - c0) ** 2 + (yy - r0) ** 2) <= (3.0 ** 2)

    def _fit_gauss(im: np.ndarray) -> tuple[float, float, float] | None:
        w = 1.0 / np.sqrt(np.where(var > 0, var, np.nan))
        good = fit_mask & np.isfinite(im) & np.isfinite(w)
        if int(good.sum()) < 6:
            return None
        amp0 = max(float(np.nanmax(im[good]) - np.nanmedian(im[good])), 1.0)
        bg0 = float(np.nanmedian(im[good]))

        def res(p):
            cx, cy, amp, sx, sy, bg = p
            mod = amp * np.exp(-0.5 * (((xx - cx) / sx) ** 2 + ((yy - cy) / sy) ** 2)) + bg
            return ((im - mod) * w)[good]

        lo = [max(0.0, c0 - 2.5), max(0.0, r0 - 2.5), 0.0, 0.3, 0.3, -np.inf]
        hi = [min(nx - 1.0, c0 + 2.5), min(ny - 1.0, r0 + 2.5), np.inf, 3.0, 3.0, np.inf]
        try:
            sol = optimize.least_squares(res, [float(c0), float(r0), amp0, 1.0, 1.0, bg0], bounds=(lo, hi), max_nfev=200)
        except Exception:
            return None
        if not sol.success or sol.x[2] <= 0:
            return None
        return float(sol.x[0]), float(sol.x[1]), float(sol.x[2])

    o_fit = _fit_gauss(oot)
    d_fit = _fit_gauss(diff)
    if o_fit is None or d_fit is None:
        return {"status": "psf_fit_failed", "n_in": int(inside.sum())}

    rng = np.random.default_rng(seed)
    sd = np.sqrt(np.where(np.isfinite(var) & (var > 0), var, 0.0))
    sims = []
    for _ in range(n_mc):
        sf = _fit_gauss(diff + rng.normal(0.0, 1.0, diff.shape) * sd)
        if sf is not None:
            sims.append(sf[:2])
    if len(sims) < max(5, n_mc // 2):
        return {"status": "mc_error_failed", "n_mc": len(sims)}

    sims_arr = np.asarray(sims)
    ec = float(max(np.std(sims_arr[:, 0], ddof=1), 1e-4))
    er = float(max(np.std(sims_arr[:, 1], ddof=1), 1e-4))
    dc = d_fit[0] - o_fit[0]
    dr = d_fit[1] - o_fit[1]
    offset_pix = math.hypot(dc, dr)
    offset_arcsec = offset_pix * KEPLER_PIXEL_ARCSEC
    offset_err_arcsec = (math.hypot(dc * ec, dr * er) / max(offset_pix, 1e-6)) * KEPLER_PIXEL_ARCSEC if offset_pix > 0 else math.hypot(ec, er) * KEPLER_PIXEL_ARCSEC
    sigma = math.sqrt((dc / ec) ** 2 + (dr / er) ** 2)
    return {
        "status": "measured",
        "n_in": int(inside.sum()),
        "n_out": int((before | after).sum()),
        "dcol_pix": dc,
        "drow_pix": dr,
        "ecol_pix": ec,
        "erow_pix": er,
        "offset_arcsec": offset_arcsec,
        "offset_err_arcsec": offset_err_arcsec,
        "offset_sigma": sigma,
        "diff_amp": d_fit[2],
        "oot_amp": o_fit[2],
        "n_mc": len(sims),
    }


def measure_window_flux(
    time_bkjd: np.ndarray,
    flux: np.ndarray,
    quality: np.ndarray,
    epoch_bkjd: float,
    duration_d: float,
    cadence_d: float,
    expected_depth: float,
    dilution_factor: float | None = None,
) -> dict[str, Any]:
    """Measure signed flux & detection power inside a frozen Kepler or TESS alias window.
    Nondetection NEVER excludes an alias (CW-CR-013 §3.3)."""
    t = np.asarray(time_bkjd, float)
    f = np.asarray(flux, float)
    q = np.asarray(quality, int)
    clean = (q == 0) & np.isfinite(t) & np.isfinite(f)
    t, f = t[clean], f[clean]

    in_m = np.abs(t - epoch_bkjd) <= 0.5 * duration_d
    oot_m = (np.abs(t - epoch_bkjd) >= 0.75 * duration_d) & (np.abs(t - epoch_bkjd) <= 3.0 * duration_d)
    expected_n = max(1.0, duration_d / cadence_d)
    n_in = int(in_m.sum())
    cov_frac = min(1.0, n_in / expected_n)
    if n_in < 3 or int(oot_m.sum()) < 6 or cov_frac < 0.5:
        return {
            "status": "coverage_insufficient",
            "n_in": n_in,
            "n_oot": int(oot_m.sum()),
            "coverage_frac": cov_frac,
            "cadence_d": cadence_d,
            "depth": None,
            "depth_err": None,
            "snr": None,
            "expected_snr": None,
            "alias_excluded": False,
        }

    med = float(np.median(f[oot_m]))
    fn = f / med
    coef = np.polyfit(t[oot_m] - epoch_bkjd, fn[oot_m], 1)
    base_in = np.polyval(coef, t[in_m] - epoch_bkjd)
    resid_oot = fn[oot_m] - np.polyval(coef, t[oot_m] - epoch_bkjd)
    sig1 = float(1.4826 * np.median(np.abs(resid_oot - np.median(resid_oot))))
    bin_n = max(1, int(round(duration_d / cadence_d)))
    beta = compute_red_noise_beta(resid_oot, min(bin_n, max(2, len(resid_oot) // 4)))
    depth = float(np.mean(base_in - fn[in_m]))
    err = float(beta * sig1 / math.sqrt(n_in)) if sig1 > 0 else float("nan")
    snr = float(depth / err) if (err > 0 and math.isfinite(err)) else float("nan")
    dil = float(dilution_factor) if (dilution_factor is not None and dilution_factor > 0) else 1.0
    exp_app_depth = expected_depth / dil
    exp_snr = float(exp_app_depth / err) if (err > 0 and math.isfinite(err)) else float("nan")

    if math.isfinite(snr) and snr >= 3.0:
        st = "dip_hint_diagnostic"
    elif math.isfinite(exp_snr) and exp_snr >= 5.0:
        st = "inconclusive_nondetection_not_exclusion"
    else:
        st = "precision_insufficient"

    return {
        "status": st,
        "n_in": n_in,
        "n_oot": int(oot_m.sum()),
        "coverage_frac": cov_frac,
        "cadence_d": cadence_d,
        "red_noise_beta": beta,
        "dilution_factor": dilution_factor,
        "depth": depth,
        "depth_err": err,
        "snr": snr,
        "expected_snr": exp_snr,
        "alias_excluded": False,  # CW-CR-013 §3.3: NEVER exclude without §6 validation
    }


# ---------------------------------------------------------------------------
# Streaming FITS readers (zero raw FITS saved to disk)
# ---------------------------------------------------------------------------


def _read_kepler_lc_key(key: str) -> dict[str, Any]:
    with open_fits(key) as buf:
        with fits.open(buf, memmap=False) as hdul:
            h0 = hdul[0].header
            h1 = hdul[1].header
            d = hdul[1].data
            t = np.asarray(d["TIME"], float)
            pdc = np.asarray(d["PDCSAP_FLUX"], float)
            sap = np.asarray(d["SAP_FLUX"], float)
            q = np.asarray(d["SAP_QUALITY"], int)
            fin = np.isfinite(t)
            return {
                "key": key,
                "t_min": float(np.nanmin(t[fin])) if fin.any() else float("nan"),
                "t_max": float(np.nanmax(t[fin])) if fin.any() else float("nan"),
                "quarter": h0.get("QUARTER"),
                "season": h0.get("SEASON"),
                "channel": h0.get("CHANNEL"),
                "module": h0.get("MODULE"),
                "output": h0.get("OUTPUT"),
                "crowdsap": float(h1["CROWDSAP"]) if "CROWDSAP" in h1 and h1["CROWDSAP"] is not None else None,
                "time": t,
                "pdc": pdc,
                "sap": sap,
                "quality": q,
            }


def _read_kepler_tpf_key(key: str) -> dict[str, Any]:
    with open_fits(key) as buf:
        raw = gzip.decompress(buf.read()) if key.endswith(".gz") else buf.read()
    with fits.open(io.BytesIO(raw), memmap=False) as hdul:
        h0 = hdul[0].header
        d = hdul[1].data
        t = np.asarray(d["TIME"], float)
        flux = np.asarray(d["FLUX"], float)
        q = np.asarray(d["QUALITY"], int)
        fin = np.isfinite(t)
        return {
            "key": key,
            "t_min": float(np.nanmin(t[fin])) if fin.any() else float("nan"),
            "t_max": float(np.nanmax(t[fin])) if fin.any() else float("nan"),
            "quarter": h0.get("QUARTER"),
            "season": h0.get("SEASON"),
            "channel": h0.get("CHANNEL"),
            "time": t,
            "flux": flux,
            "quality": q,
        }


def _read_tess_lc_key(key: str, is_qlp: bool) -> dict[str, Any]:
    with open_fits(key) as buf:
        with fits.open(buf, memmap=False) as hdul:
            h0 = hdul[0].header
            h1 = hdul[1].header
            d = hdul[1].data
            t_btjd = np.asarray(d["TIME"], float)
            t_bkjd = t_btjd + BTJD_TO_BKJD
            if is_qlp:
                col = "KSPSAP_FLUX" if "KSPSAP_FLUX" in d.names else "SAP_FLUX"
                flux = np.asarray(d[col], float)
                q = np.asarray(d["QUALITY"], int) if "QUALITY" in d.names else np.zeros(len(t_btjd), int)
                product = f"QLP:{col}"
            else:
                col = "PDCSAP_FLUX" if "PDCSAP_FLUX" in d.names else "SAP_FLUX"
                flux = np.asarray(d[col], float)
                q = np.asarray(d["QUALITY"], int)
                product = f"SPOC:{col}"
            fin = np.isfinite(t_bkjd)
            cad = float(np.nanmedian(np.diff(np.sort(t_bkjd[fin])))) if int(fin.sum()) > 2 else 0.001389
            return {
                "key": key,
                "product": product,
                "sector": h0.get("SECTOR"),
                "cadence_d": cad,
                "crowdsap": float(h1["CROWDSAP"]) if "CROWDSAP" in h1 and h1["CROWDSAP"] is not None else None,
                "time_bkjd": t_bkjd,
                "flux": flux,
                "quality": q,
            }


def _kepler_key_quarter_bounds(lc_keys: list[str]) -> list[tuple[str, float, float]]:
    """Map Kepler quarter filenames to approximate BKJD windows without downloading FITS,
    using the UTC timestamp embedded in kplrXXXXXXXXX-YYYYDDDHHMMSS_llc.fits."""
    out = []
    for k in lc_keys:
        fname = k.rsplit("/", 1)[-1]
        ts = fname.split("-")[1].split("_")[0]  # YYYYDDDHHMMSS (end of quarter)
        yr, doy = int(ts[:4]), int(ts[4:7])
        t_end = float(Time(f"{yr}:{doy:03d}:00:00:00", format="yday", scale="utc").tdb.jd) - BKJD_OFFSET
        out.append((k, t_end - 105.0, t_end + 5.0))
    return out


# ---------------------------------------------------------------------------
# Stage A1 Runner
# ---------------------------------------------------------------------------


def run_stage_a1(freeze_path: Path, out_dir: Path, skye_table: Path | None = None) -> dict[str, Any]:
    """Execute CW-CR-013 Stage A1 within the binding 30-minute aggregate wall/worker cap."""
    freeze, freeze_sha = verify_freeze(freeze_path)
    thresholds = freeze["thresholds"]
    wall_cap = float(thresholds["wall_cap_seconds"])
    seed = int(freeze["seed"])

    t_start = time.monotonic()
    started_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out_dir.mkdir(parents=True, exist_ok=True)

    skye_epochs: np.ndarray | None = None
    if skye_table is not None and skye_table.is_file():
        skye_data = json.loads(skye_table.read_text(encoding="utf-8"))
        skye_epochs = np.asarray(skye_data.get("epochs_bkjd", []), float)

    def _cap_exceeded() -> bool:
        return (time.monotonic() - t_start) >= wall_cap

    cases_out = []
    partial_cap_hit = False

    for tgt in freeze["targets"]:
        if _cap_exceeded():
            partial_cap_hit = True
            break
        kic = int(tgt["kic"])
        t_case0 = time.monotonic()
        t1, t2 = [float(x) for x in tgt["epochs_bkjd"]]
        dur_init = float(tgt["pilot_duration_d"])
        dr25 = tgt["dr25_stellar"]
        t14_circ = float(tgt["t14_circ_at_dt_d"])

        # Stream Kepler LC quarters covering the 2 target events + 8 off-event controls
        needed_epochs = [t1, t2] + [float(c["epoch_bkjd"]) for c in tgt["matched_off_event_controls"]]
        key_bounds = _kepler_key_quarter_bounds(tgt["kepler_lc_keys"])
        lc_cache: dict[str, dict[str, Any]] = {}

        def _get_lc_for_epoch(ep: float) -> dict[str, Any] | None:
            for k, lo, hi in key_bounds:
                if lo - 10.0 <= ep <= hi + 10.0:
                    if k not in lc_cache:
                        if _cap_exceeded():
                            return None
                        lc_cache[k] = _read_kepler_lc_key(k)
                    rec = lc_cache[k]
                    if rec["t_min"] - 3.0 <= ep <= rec["t_max"] + 3.0:
                        return rec
            return None

        ev_forensics = []
        ev_inverted = []
        ev_fits = []
        ev_detectors = []
        for idx, ep in enumerate([t1, t2], start=1):
            lc = _get_lc_for_epoch(ep)
            if lc is None:
                ev_forensics.append({"epoch_bkjd": ep, "pass_binding": False, "fail_reasons": ["no_lc_quarter_or_cap"]})
                ev_inverted.append({"epoch_bkjd": ep, "pass_binding": False, "fail_reasons": ["no_lc_quarter_or_cap"]})
                ev_fits.append({"status": "no_lc_quarter_or_cap"})
                ev_detectors.append({"event": idx, "quarter": None})
                continue
            ev_detectors.append({
                "event": idx,
                "key": lc["key"],
                "quarter": lc["quarter"],
                "season": lc["season"],
                "channel": lc["channel"],
                "module": lc["module"],
                "output": lc["output"],
                "crowdsap": lc["crowdsap"],
            })
            f_pos = measure_event_forensics(lc["time"], lc["pdc"], lc["sap"], lc["quality"], ep, dur_init, sign=1, thresholds=thresholds)
            f_neg = measure_event_forensics(lc["time"], lc["pdc"], lc["sap"], lc["quality"], ep, dur_init, sign=-1, thresholds=thresholds)
            if skye_epochs is not None:
                n_skye = int(np.sum(np.abs(skye_epochs - ep) <= float(thresholds["skye_window_d"])))
                f_pos["skye_coincidence_count"] = n_skye
                f_pos["skye_status"] = "vetoed" if n_skye >= int(thresholds["skye_coincidence_veto_min"]) else "below_veto"
                if n_skye >= int(thresholds["skye_coincidence_veto_min"]):
                    f_pos["pass_binding"] = False
                    f_pos["fail_reasons"].append("skye_detector_coincidence_veto")
            else:
                f_pos["skye_coincidence_count"] = None
                f_pos["skye_status"] = "unresolved_table_absent"
            ev_forensics.append(f_pos)
            ev_inverted.append(f_neg)

            clean = (lc["quality"] == 0) & np.isfinite(lc["time"]) & np.isfinite(lc["pdc"])
            med = float(np.nanmedian(lc["pdc"][clean])) if clean.any() else 1.0
            ev_fits.append(
                fit_single_trapezoid(lc["time"][clean], lc["pdc"][clean] / med, ep, dur_init, lc["crowdsap"], seed=seed + kic + idx)
            )

        # Matched off-event controls
        ctrl_results = []
        for ctrl in tgt["matched_off_event_controls"]:
            if _cap_exceeded():
                partial_cap_hit = True
                break
            ep = float(ctrl["epoch_bkjd"])
            lc = _get_lc_for_epoch(ep)
            if lc is None:
                ctrl_results.append({**ctrl, "status": "no_quarter_or_cap", "pass_binding": False})
                continue
            r_c = measure_event_forensics(lc["time"], lc["pdc"], lc["sap"], lc["quality"], ep, dur_init, sign=1, thresholds=thresholds)
            ctrl_results.append({**ctrl, "quarter": lc["quarter"], "pdc_snr": r_c["pdc_snr"], "sap_snr": r_c["sap_snr"], "pass_binding": r_c["pass_binding"]})

        pair_eval = evaluate_pair_gates(
            ev_forensics[0], ev_forensics[1], ev_fits[0], ev_fits[1],
            dr25["radius_rsun"], t14_circ, thresholds=thresholds,
        )

        # Stop-on-failure check (§3.4): if binding §3.1–3.2 failed, stop case cleanly before TPF/TESS!
        tpf_results = []
        kepler_alias_results = []
        tess_alias_results = []

        if not pair_eval["pass_binding"]:
            disposition = "eliminated"
            stop_reason = "; ".join(pair_eval["fail_reasons"])
        else:
            # Per-event Kepler TPF difference images
            tpf_bounds = _kepler_key_quarter_bounds(tgt["kepler_tpf_keys"])
            tpf_cache: dict[str, dict[str, Any]] = {}
            for idx, ep in enumerate([t1, t2], start=1):
                if _cap_exceeded():
                    partial_cap_hit = True
                    break
                tpf_rec = None
                for k, lo, hi in tpf_bounds:
                    if lo - 10.0 <= ep <= hi + 10.0:
                        if k not in tpf_cache:
                            tpf_cache[k] = _read_kepler_tpf_key(k)
                        if tpf_cache[k]["t_min"] - 3.0 <= ep <= tpf_cache[k]["t_max"] + 3.0:
                            tpf_rec = tpf_cache[k]
                            break
                if tpf_rec is None:
                    tpf_results.append({"event": idx, "epoch_bkjd": ep, "status": "tpf_quarter_missing"})
                else:
                    res_tpf = measure_tpf_difference_image(
                        tpf_rec["time"], tpf_rec["flux"], tpf_rec["quality"], ep,
                        ev_fits[idx - 1].get("duration_d", dur_init), seed=seed + kic + 100 + idx,
                    )
                    tpf_results.append({
                        "event": idx,
                        "epoch_bkjd": ep,
                        "key": tpf_rec["key"],
                        "quarter": tpf_rec["quarter"],
                        "season": tpf_rec["season"],
                        "channel": tpf_rec["channel"],
                        **res_tpf,
                    })

            # Frozen Kepler extra alias windows (for k=1,2,3 + all k for KIC 9450647)
            exp_depth = float(pair_eval["metrics"]["depth_corr_wmean"])
            for al in tgt["aliases"]:
                for kw in al["kepler_extra_windows"]:
                    if _cap_exceeded():
                        partial_cap_hit = True
                        break
                    ep = float(kw["epoch_bkjd"])
                    lc = _get_lc_for_epoch(ep)
                    if lc is None:
                        kepler_alias_results.append({"k": al["k"], "period_d": al["period_d"], **kw, "status": "no_kepler_quarter", "alias_excluded": False})
                        continue
                    m = measure_window_flux(lc["time"], lc["pdc"], lc["quality"], ep, dur_init, KEPLER_CADENCE_D, exp_depth, dilution_factor=1.0)
                    kepler_alias_results.append({"k": al["k"], "period_d": al["period_d"], **kw, "quarter": lc["quarter"], **m})

            # Frozen TESS archival alias windows (SPOC primary, QLP fallback)
            tess_cache: dict[tuple[int, str], dict[str, Any]] = {}
            cont = tgt.get("tic_contratio")
            dil_tess = (1.0 + float(cont)) if cont is not None else None
            for al in tgt["aliases"]:
                for tw in al["tess_windows"]:
                    if _cap_exceeded():
                        partial_cap_hit = True
                        break
                    sec = int(tw["sector"])
                    spoc_keys = tgt["tess_spoc_keys"].get(str(sec), [])
                    qlp_keys = tgt["tess_qlp_keys"].get(str(sec), [])
                    if spoc_keys:
                        ck = (sec, "spoc")
                        if ck not in tess_cache:
                            tess_cache[ck] = _read_tess_lc_key(spoc_keys[0], is_qlp=False)
                        trec = tess_cache[ck]
                    elif qlp_keys:
                        ck = (sec, "qlp")
                        if ck not in tess_cache:
                            tess_cache[ck] = _read_tess_lc_key(qlp_keys[0], is_qlp=True)
                        trec = tess_cache[ck]
                    else:
                        tess_alias_results.append({"k": al["k"], "period_d": al["period_d"], **tw, "status": "no_tess_product", "alias_excluded": False})
                        continue
                    m = measure_window_flux(trec["time_bkjd"], trec["flux"], trec["quality"], float(tw["epoch_bkjd"]), dur_init, trec["cadence_d"], exp_depth, dilution_factor=dil_tess)
                    tess_alias_results.append({
                        "k": al["k"],
                        "period_d": al["period_d"],
                        **tw,
                        "product": trec["product"],
                        "key": trec["key"],
                        "bandpass": "TESS",
                        **m,
                    })

            disposition = "investigated_signal"
            stop_reason = None

        unresolved_items = [
            "aggregate_dio_requires_3_quarters_two_events_cannot_clear",
        ]
        if skye_epochs is None:
            unresolved_items.append("skye_detector_coincidence_table_absent")
        if tgt["a0_catalogue_status"] != "no_match_in_examined_sources":
            unresolved_items.append(tgt["a0_catalogue_status"])
        if pair_eval["metrics"].get("crowdsap_missing"):
            unresolved_items.append("crowdsap_missing_on_at_least_one_event")

        cases_out.append({
            "kic": kic,
            "pair_id": tgt["pair_id"],
            "disposition": disposition,
            "planet_candidate": False,
            "stop_reason": stop_reason,
            "elapsed_s": round(time.monotonic() - t_case0, 2),
            "gaia_dr4_30arcsec": {
                "state": tgt["gaia_dr4_cone_state"],
                "n_sources": tgt["gaia_dr4_n_sources_30arcsec"],
                "nearest_neighbour_arcsec": tgt["gaia_dr4_nearest_neighbour_arcsec"],
                "nearest_neighbour_gmag": tgt["gaia_dr4_nearest_neighbour_gmag"],
            },
            "detectors": ev_detectors,
            "event_forensics": ev_forensics,
            "event_inverted_polarity": ev_inverted,
            "trapezoid_fits": ev_fits,
            "pair_gates": pair_eval,
            "matched_off_event_controls": ctrl_results,
            "controls_passing_binding": sum(1 for c in ctrl_results if c.get("pass_binding")),
            "tpf_difference_images": tpf_results,
            "dio_aggregate_status": "unresolved_fewer_than_3_quarters",
            "kepler_alias_windows": kepler_alias_results,
            "tess_alias_windows": tess_alias_results,
            "unresolved_items": unresolved_items,
        })

    total_elapsed = round(time.monotonic() - t_start, 2)
    results = {
        "schema": "coldworlds-q20-a1-results-v1",
        "authority": "CW-CR-013 §§2–5",
        "freeze_file": str(freeze_path),
        "freeze_sha256": freeze_sha,
        "started_at_utc": started_utc,
        "finished_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "elapsed_seconds": total_elapsed,
        "workers": 1,
        "partial_cap_hit": partial_cap_hit,
        "cases": cases_out,
    }
    res_json_path = out_dir / "q20-a1-results.json"
    res_json_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")

    md = render_report(results)
    md_path = out_dir / "q20-a1-report.md"
    md_path.write_text(md, encoding="utf-8")

    sha_lines = [
        f"{sha256_file(res_json_path)}  {res_json_path.name}",
        f"{sha256_file(md_path)}  {md_path.name}",
    ]
    (out_dir / "q20-a1-receipt.sha256").write_text("\n".join(sha_lines) + "\n", encoding="utf-8")
    return results


def render_report(results: dict[str, Any]) -> str:
    lines = [
        "# CW-CR-013 Stage A1 Three-Signal Elimination Report",
        "",
        f"- **Authority:** {results['authority']}",
        f"- **Freeze:** `{results['freeze_file']}` (SHA-256 `{results['freeze_sha256']}`)",
        f"- **Run window:** `{results['started_at_utc']}` → `{results['finished_at_utc']}` ({results['elapsed_seconds']} s, `workers = {results['workers']}`, `partial_cap_hit = {results['partial_cap_hit']}`)",
        "- **Non-confirmatory notice:** All three cases were selected with knowledge of pilot outcomes; maximum admissible class is `investigated_signal` with `planet_candidate: false`.",
        "",
        "## Summary",
        "",
        "| KIC | Pair ID | Disposition | `planet_candidate` | Controls Passing | Stop Reason / Unresolved |",
        "|---:|---|---|---|---:|---|",
    ]
    for c in results["cases"]:
        note = c["stop_reason"] or (", ".join(c["unresolved_items"]) if c["unresolved_items"] else "none")
        lines.append(
            f"| {c['kic']} | `{c['pair_id']}` | **{c['disposition']}** | `{c['planet_candidate']}` | "
            f"{c['controls_passing_binding']}/{len(c['matched_off_event_controls'])} | {note} |"
        )
    for c in results["cases"]:
        lines += [
            "",
            f"## KIC {c['kic']} (`{c['pair_id']}`)",
            f"- **Disposition:** `{c['disposition']}` (`planet_candidate: false`; elapsed `{c['elapsed_s']} s`)",
            f"- **Gaia DR4 30″ cone:** `{c['gaia_dr4_30arcsec']['state']}`, `{c['gaia_dr4_30arcsec']['n_sources']}` sources, nearest neighbour `{c['gaia_dr4_30arcsec']['nearest_neighbour_arcsec']}`″ (G = `{c['gaia_dr4_30arcsec']['nearest_neighbour_gmag']}`).",
            f"- **Pair gates:** pass=`{c['pair_gates']['pass_binding']}`, fails=`{c['pair_gates']['fail_reasons']}`, flags=`{c['pair_gates']['flags']}`.",
            f"- **DIO aggregate:** `{c['dio_aggregate_status']}`.",
        ]
        if c["tpf_difference_images"]:
            lines.append("- **Per-event TPF difference images:**")
            for ti in c["tpf_difference_images"]:
                if ti.get("status") == "measured":
                    lines.append(
                        f"  - Event {ti['event']} (Q{ti['quarter']}, Ch {ti['channel']}, S{ti['season']}): "
                        f"offset `{ti['offset_arcsec']:.2f} ± {ti['offset_err_arcsec']:.2f}`″ (`{ti['offset_sigma']:.2f}σ`)"
                    )
                else:
                    lines.append(f"  - Event {ti['event']}: `{ti.get('status')}`")
        if c["kepler_alias_windows"]:
            hits = [w for w in c["kepler_alias_windows"] if w.get("status") == "dip_hint_diagnostic"]
            lines.append(f"- **Kepler alias windows checked:** `{len(c['kepler_alias_windows'])}` (`{len(hits)}` diagnostic dip hints; zero aliases excluded).")
        if c["tess_alias_windows"]:
            hits = [w for w in c["tess_alias_windows"] if w.get("status") == "dip_hint_diagnostic"]
            lines.append(f"- **TESS archival alias windows checked:** `{len(c['tess_alias_windows'])}` (`{len(hits)}` diagnostic dip hints; zero aliases excluded).")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_b = sub.add_parser("build-freeze")
    p_b.add_argument("--out", type=Path, default=Path("docs/reports/Q20-A1/freeze-v1.json"))

    p_v = sub.add_parser("verify-freeze")
    p_v.add_argument("freeze", type=Path)

    p_r = sub.add_parser("run")
    p_r.add_argument("freeze", type=Path)
    p_r.add_argument("--out", type=Path, default=Path("docs/reports/Q20-A1/results"))
    p_r.add_argument("--skye-table", type=Path, default=None)

    args = ap.parse_args(argv)
    if args.cmd == "build-freeze":
        info = build_freeze(args.out)
        print(json.dumps(info, indent=2))
        return 0
    if args.cmd == "verify-freeze":
        data, sha = verify_freeze(args.freeze)
        print(f"OK {args.freeze} sha256={sha} targets={[t['kic'] for t in data['targets']]}")
        return 0
    if args.cmd == "run":
        res = run_stage_a1(args.freeze, args.out, skye_table=args.skye_table)
        print(f"DONE elapsed={res['elapsed_seconds']}s partial_cap_hit={res['partial_cap_hit']}")
        for c in res["cases"]:
            print(f"  KIC {c['kic']}: {c['disposition']} (controls={c['controls_passing_binding']}/{len(c['matched_off_event_controls'])})")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
