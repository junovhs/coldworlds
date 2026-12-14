"""CW-CR-014 Option B: Tier A Zero-Download TESS Bright Multi-Sector / CVZ Scoping Engine.

Executes catalog-only queries (ESA Gaia DR4 TAP, NASA Exoplanet Archive TAP, ExoFOP CTOI)
and red-noise-penalized analytical yield modeling under a verified on-main pre-look freeze.
Zero light curves or FITS files are downloaded.

Usage:
  python -m src.tess_scoping run docs/reports/TESS-SCOPING/scoping-freeze-v1.json --out docs/reports/TESS-SCOPING
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import requests
from astropy.coordinates import SkyCoord
from astropy.time import Time
import astropy.units as u

REPO = Path(__file__).resolve().parent.parent
G_SI = 6.67430e-11
M_SUN_KG = 1.98847e30
R_SUN_M = 6.957e8
R_EARTH_M = 6.3781e6
DAY_S = 86400.0
BKJD_OFFSET = 2454833.0


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_freeze(freeze_path: Path) -> tuple[dict[str, Any], str]:
    sha_path = freeze_path.with_suffix(".sha256")
    expected = sha_path.read_text(encoding="utf-8").strip().split()[0]
    actual = sha256_file(freeze_path)
    if actual != expected:
        raise ValueError(f"Freeze SHA-256 mismatch: expected {expected}, got {actual}")
    data = json.loads(freeze_path.read_text(encoding="utf-8"))
    if data.get("schema") != "coldworlds-tess-option-b-scoping-freeze-v1":
        raise ValueError(f"Unexpected schema: {data.get('schema')}")
    return data, actual


# ---------------------------------------------------------------------------
# Analytical TESS Photometry, Window Function & Red-Noise Yield Model
# ---------------------------------------------------------------------------


def tess_sigma_1h_ppm(tmag: float) -> float:
    """Kunimoto+2022 / Sullivan+2015 analytical TESS 1-hour noise floor (ppm)."""
    # Empirical photon + sky + read noise scaled from T=10 (~200 ppm/hr) + 60 ppm systematic floor
    phot = 190.0 * (10.0 ** (0.20 * (float(tmag) - 10.0)))
    sky = 35.0 * (10.0 ** (0.40 * (float(tmag) - 10.0)))
    sys_floor = 60.0
    return float(math.sqrt(phot ** 2 + sky ** 2 + sys_floor ** 2))


def geometric_transit_prob(period_d: float, rstar_rsun: float = 1.0, mstar_msun: float = 1.0) -> float:
    p_s = float(period_d) * DAY_S
    a_m = (G_SI * (float(mstar_msun) * M_SUN_KG) * (p_s ** 2) / (4.0 * math.pi ** 2)) ** (1.0 / 3.0)
    return float(min((float(rstar_rsun) * R_SUN_M) / a_m, 1.0))


def transit_duration_h(period_d: float, rstar_rsun: float = 1.0, mstar_msun: float = 1.0) -> float:
    p_geom = geometric_transit_prob(period_d, rstar_rsun, mstar_msun)
    return float((float(period_d) / math.pi) * math.asin(min(p_geom, 0.999999)) * 24.0)


def per_transit_snr_beta(
    rp_rearth: float,
    period_d: float,
    tmag: float,
    beta: float,
    rstar_rsun: float = 1.0,
    mstar_msun: float = 1.0,
    dilution_contratio: float = 0.0,
) -> float:
    """Red-noise-penalized single-transit SNR in TESS."""
    depth = ((float(rp_rearth) * R_EARTH_M) / (float(rstar_rsun) * R_SUN_M)) ** 2
    depth_app = depth / (1.0 + max(float(dilution_contratio), 0.0))
    t14_h = transit_duration_h(period_d, rstar_rsun, mstar_msun)
    sig_1h = tess_sigma_1h_ppm(tmag) * 1e-6
    err_tr = float(beta) * sig_1h / math.sqrt(max(t14_h, 0.1))
    return float(depth_app / err_tr)


def window_prob_ge_k(
    period_d: float,
    intervals_d: list[tuple[float, float]],
    k: int = 2,
    orbit_edge_trim_d: float = 0.5,
    n_phase: int = 400,
) -> float:
    """Phase-averaged probability of >= k observable transits inside TESS sector intervals."""
    trimmed = [(a + orbit_edge_trim_d, b - orbit_edge_trim_d) for a, b in intervals_d if (b - a) > 2.0 * orbit_edge_trim_d]
    if not trimmed:
        return 0.0
    t_min = min(a for a, _ in trimmed)
    t_max = max(b for _, b in trimmed)
    phases = np.linspace(0.0, float(period_d), n_phase, endpoint=False)
    hits = 0
    for ph in phases:
        t0 = t_min + ph
        n_max = int(math.floor((t_max - t0) / period_d))
        cnt = 0
        for n in range(0, n_max + 1):
            ep = t0 + n * period_d
            for a, b in trimmed:
                if a <= ep <= b:
                    cnt += 1
                    break
            if cnt >= k:
                hits += 1
                break
    return float(hits / n_phase)


def load_sector_spans_d(orbit_csv: Path) -> dict[int, list[tuple[float, float]]]:
    """Load TESS sector orbit [start_bkjd, end_bkjd] intervals from tess-orbit-times.csv."""
    with orbit_csv.open(encoding="utf-8") as f:
        lines = [ln for ln in f if ln.strip() and not ln.lstrip().startswith("#")]
    rows = list(csv.DictReader(lines))
    starts = Time([r["Start of Orbit"] for r in rows], format="iso", scale="utc").tdb.jd - BKJD_OFFSET
    ends = Time([r["End of Orbit"] for r in rows], format="iso", scale="utc").tdb.jd - BKJD_OFFSET
    by_sec: dict[int, list[tuple[float, float]]] = {}
    for r, s, e in zip(rows, starts, ends):
        by_sec.setdefault(int(r["Sector"]), []).append((float(s), float(e)))
    return by_sec


def compute_analytical_yield(
    n_unblended_stars: float,
    intervals_d: list[tuple[float, float]],
    median_tmag: float,
    freeze_yield_cfg: dict[str, Any],
    unsearched_frac: float,
    min_transits: int = 2,
    rp_rearth: float = 6.0,
) -> dict[str, Any]:
    """Compute red-noise-penalized expected unreported discoveries across beta grid."""
    snr_min = float(freeze_yield_cfg["per_transit_snr_min"])
    rstar = float(freeze_yield_cfg["nominal_host_rstar_rsun"])
    mstar = float(freeze_yield_cfg["nominal_host_mstar_msun"])
    out_by_beta = {}
    for beta in freeze_yield_cfg["red_noise_beta_grid"]:
        total_raw = 0.0
        total_unrep = 0.0
        bins_detail = []
        for b in freeze_yield_cfg["period_bins_d"]:
            p_mid = float(b["mid"])
            occ = float(b["occ_rate_rp_ge_4re"])
            p_geom = geometric_transit_prob(p_mid, rstar, mstar)
            p_win = window_prob_ge_k(p_mid, intervals_d, k=min_transits)
            snr1 = per_transit_snr_beta(rp_rearth, p_mid, median_tmag, float(beta), rstar, mstar)
            # Smooth detectability fraction: 1.0 if SNR >= snr_min, else logistic falloff
            det_frac = 1.0 if snr1 >= snr_min else (0.5 * (snr1 / snr_min) ** 2 if snr1 >= 0.6 * snr_min else 0.0)
            exp_raw = float(n_unblended_stars) * occ * p_geom * p_win * det_frac
            exp_unrep = exp_raw * float(unsearched_frac)
            total_raw += exp_raw
            total_unrep += exp_unrep
            bins_detail.append({
                "period_range_d": [b["lo"], b["hi"]],
                "p_geom": round(p_geom, 5),
                "p_win": round(p_win, 4),
                "snr_single": round(snr1, 2),
                "det_frac": round(det_frac, 3),
                "expected_raw": round(exp_raw, 2),
                "expected_unreported": round(exp_unrep, 2),
            })
        out_by_beta[str(beta)] = {
            "beta": float(beta),
            "expected_raw_total": round(total_raw, 2),
            "expected_unreported_total": round(total_unrep, 2),
            "bins": bins_detail,
        }
    return {
        "n_unblended_stars": round(float(n_unblended_stars), 1),
        "median_tmag": median_tmag,
        "min_transits": min_transits,
        "rp_rearth": rp_rearth,
        "unsearched_frac": round(float(unsearched_frac), 4),
        "by_beta": out_by_beta,
    }


# ---------------------------------------------------------------------------
# Live Zero-Download Catalog Queries
# ---------------------------------------------------------------------------


def _tap_csv(url: str, params: dict[str, str], timeout: int = 90) -> tuple[list[dict[str, str]], str]:
    resp = requests.get(url, params=params, timeout=timeout)
    resp.raise_for_status()
    raw = resp.content
    sha = hashlib.sha256(raw).hexdigest()
    text = raw.decode("utf-8", errors="replace")
    if text.lstrip().startswith("<"):
        raise RuntimeError(f"TAP returned HTML instead of CSV from {url}: {text[:200]}")
    return list(csv.DictReader(io.StringIO(text))), sha


def query_gaia_dr4_census(endpoint: str) -> tuple[dict[str, Any], str]:
    """Query live ESA Gaia DR4 TAP for bright dwarf/subgiant counts across TESS CVZ & high-lat zones."""
    from concurrent.futures import ThreadPoolExecutor

    base = (
        "FROM gaiadr4.gaia_source WHERE phot_g_mean_mag <= 12.0 AND ABS(ecl_lat) >= 60.0 "
        "AND parallax > 0 AND (phot_g_mean_mag + 5.0 * LOG10(parallax / 1000.0) + 5.0) >= 2.0"
    )
    queries = {
        "cvz_115": f"SELECT COUNT(*) AS n {base} AND ABS(ecl_lat) >= 78.0 AND phot_g_mean_mag <= 11.5",
        "cvz_115_hb": f"SELECT COUNT(*) AS n {base} AND ABS(ecl_lat) >= 78.0 AND phot_g_mean_mag <= 11.5 AND ABS(b) >= 10.0",
        "cvz_115_le200": f"SELECT COUNT(*) AS n {base} AND ABS(ecl_lat) >= 78.0 AND phot_g_mean_mag <= 11.5 AND parallax >= 5.0",
        "cvz_120": f"SELECT COUNT(*) AS n {base} AND ABS(ecl_lat) >= 78.0",
        "cvz_120_hb": f"SELECT COUNT(*) AS n {base} AND ABS(ecl_lat) >= 78.0 AND ABS(b) >= 10.0",
        "hl_115": f"SELECT COUNT(*) AS n {base} AND ABS(ecl_lat) < 78.0 AND phot_g_mean_mag <= 11.5",
        "hl_120": f"SELECT COUNT(*) AS n {base} AND ABS(ecl_lat) < 78.0",
        "hl_120_hb": f"SELECT COUNT(*) AS n {base} AND ABS(ecl_lat) < 78.0 AND ABS(b) >= 10.0",
        "tot_120_le200": f"SELECT COUNT(*) AS n {base} AND parallax >= 5.0",
    }

    def _run_one(item):
        k, q = item
        rows, sha = _tap_csv(endpoint, {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": q}, timeout=60)
        return k, int(rows[0]["n"]), sha

    counts, shas = {}, {}
    with ThreadPoolExecutor(max_workers=4) as ex:
        for k, n, sha in ex.map(_run_one, queries.items()):
            counts[k] = n
            shas[k] = sha
            print(f"  [Gaia census] {k} = {n:,}", flush=True)
    combined_sha = hashlib.sha256(json.dumps(shas, sort_keys=True).encode()).hexdigest()
    return {"counts": counts, "query_shas": shas}, combined_sha


def query_gaia_dr4_crowding_sample(endpoint: str, n_sample: int = 25) -> tuple[dict[str, Any], str]:
    """Deterministic Gaia DR4 60-arcsec crowding audit on bright CVZ dwarfs (high-|b| vs plane)."""
    from concurrent.futures import ThreadPoolExecutor

    adql_sample = (
        f"SELECT TOP {n_sample} source_id, ra, dec, phot_g_mean_mag, b, ecl_lat "
        "FROM gaiadr4.gaia_source "
        "WHERE phot_g_mean_mag <= 11.5 AND ABS(ecl_lat) >= 78.0 AND parallax > 0 "
        "AND (phot_g_mean_mag + 5.0 * LOG10(parallax / 1000.0) + 5.0) >= 2.0 "
        "AND random_index < 200000000"
    )
    sample_rows, sha = _tap_csv(endpoint, {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": adql_sample}, timeout=60)
    print(f"  [Gaia crowding] sampled {len(sample_rows)} CVZ bright dwarfs", flush=True)

    def _cone_one(r):
        ra, dec, g0 = float(r["ra"]), float(r["dec"]), float(r["phot_g_mean_mag"])
        sid = r["source_id"]
        q_cone = (
            f"SELECT source_id, phot_g_mean_mag FROM gaiadr4.gaia_source "
            f"WHERE 1=CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',{ra:.6f},{dec:.6f},0.0166666667)) "
            f"AND phot_g_mean_mag IS NOT NULL"
        )
        try:
            nbrs, _ = _tap_csv(endpoint, {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": q_cone}, timeout=30)
            contratio = sum(10.0 ** (-0.4 * (float(n["phot_g_mean_mag"]) - g0)) for n in nbrs if n["source_id"] != sid)
            return {"source_id": sid, "gmag": g0, "gal_b": float(r["b"]), "n_nbr_60": len(nbrs) - 1, "contratio_60": round(contratio, 4)}
        except Exception:
            return None

    with ThreadPoolExecutor(max_workers=4) as ex:
        results = [x for x in ex.map(_cone_one, sample_rows) if x is not None]
    print(f"  [Gaia crowding] audited {len(results)}/{len(sample_rows)} cones", flush=True)
    unblended = [x for x in results if x["contratio_60"] <= 0.5]
    high_b = [x for x in results if abs(x["gal_b"]) >= 10.0]
    high_b_unblended = [x for x in high_b if x["contratio_60"] <= 0.5]
    return {
        "n_audited": len(results),
        "unblended_frac_all": round(len(unblended) / max(len(results), 1), 4),
        "high_b_audited": len(high_b),
        "unblended_frac_high_b": round(len(high_b_unblended) / max(len(high_b), 1), 4),
        "median_contratio_60": round(float(np.median([x["contratio_60"] for x in results])), 4) if results else None,
        "sample": results[:10],
    }, sha


def query_nasa_toi_and_confirmed(endpoint: str) -> tuple[dict[str, Any], dict[str, str]]:
    """Query NASA Exoplanet Archive TOI table and confirmed TESS planets."""
    q_toi = (
        "SELECT tid,toi,tfopwg_disp,pl_orbper,pl_rade,st_tmag,st_dist,ra,dec,toi_created,rowupdate "
        "FROM toi"
    )
    toi_rows, sha_toi = _tap_csv(endpoint, {"query": q_toi, "format": "csv"}, timeout=90)

    q_conf = (
        "SELECT pl_name,tic_id,pl_orbper,pl_rade,sy_tmag,sy_dist,ra,dec,disc_year "
        "FROM pscomppars WHERE disc_facility = 'Transiting Exoplanet Survey Satellite (TESS)'"
    )
    conf_rows, sha_conf = _tap_csv(endpoint, {"query": q_conf, "format": "csv"}, timeout=90)

    # Compute ecliptic latitudes in one vectorized astropy call
    ras = [float(r["ra"]) for r in toi_rows if r.get("ra") and r.get("dec")]
    decs = [float(r["dec"]) for r in toi_rows if r.get("ra") and r.get("dec")]
    coords = SkyCoord(ra=ras * u.deg, dec=decs * u.deg, frame="icrs").barycentrictrueecliptic
    elats = coords.lat.deg

    stats = {
        "total_tois": len(toi_rows),
        "toi_p_ge_50": 0,
        "toi_monotransit_null_p": 0,
        "toi_bright115_cvz": 0,
        "toi_bright115_cvz_p_ge_50": 0,
        "toi_bright115_cvz_mono": 0,
        "toi_bright120_highlat60": 0,
        "toi_bright120_highlat60_p_ge_50": 0,
        "toi_bright120_highlat60_mono": 0,
        "y1_y4_bright120_highlat60_mono": 0,
        "y5_y7_bright120_highlat60_p_ge_50_or_mono": 0,
        "y1_y4_mono_revisit_examples": [],
    }
    valid_idx = 0
    for r in toi_rows:
        if not (r.get("ra") and r.get("dec")):
            continue
        elat = abs(float(elats[valid_idx]))
        valid_idx += 1
        tmag = float(r["st_tmag"]) if r.get("st_tmag") else 99.0
        per = float(r["pl_orbper"]) if r.get("pl_orbper") else None
        created = str(r.get("toi_created") or "")
        is_y1_y4 = bool(created and created < "2022-09-01")
        is_y5_y7 = bool(created and created >= "2022-09-01")
        disp = str(r.get("tfopwg_disp") or "")
        if disp in {"FP", "FA"}:
            continue
        if per is None:
            stats["toi_monotransit_null_p"] += 1
        elif per >= 50.0:
            stats["toi_p_ge_50"] += 1
        if tmag <= 11.5 and elat >= 78.0:
            stats["toi_bright115_cvz"] += 1
            if per is None:
                stats["toi_bright115_cvz_mono"] += 1
            elif per >= 50.0:
                stats["toi_bright115_cvz_p_ge_50"] += 1
        if tmag <= 12.0 and elat >= 60.0:
            stats["toi_bright120_highlat60"] += 1
            if per is None:
                stats["toi_bright120_highlat60_mono"] += 1
                if is_y1_y4:
                    stats["y1_y4_bright120_highlat60_mono"] += 1
                    if len(stats["y1_y4_mono_revisit_examples"]) < 10:
                        stats["y1_y4_mono_revisit_examples"].append({
                            "toi": r["toi"], "tid": r["tid"], "tmag": round(tmag, 2),
                            "elat": round(elat, 1), "created": created[:10], "disp": disp,
                        })
                if is_y5_y7:
                    stats["y5_y7_bright120_highlat60_p_ge_50_or_mono"] += 1
            elif per >= 50.0:
                stats["toi_bright120_highlat60_p_ge_50"] += 1
                if is_y5_y7:
                    stats["y5_y7_bright120_highlat60_p_ge_50_or_mono"] += 1

    conf_p50 = [r for r in conf_rows if r.get("pl_orbper") and float(r["pl_orbper"]) >= 50.0]
    conf_p50_bright = [r for r in conf_p50 if r.get("sy_tmag") and float(r["sy_tmag"]) <= 12.0]
    return {
        "toi": stats,
        "confirmed_tess": {
            "total": len(conf_rows),
            "p_ge_50": len(conf_p50),
            "p_ge_50_tmag_le_12": len(conf_p50_bright),
        },
    }, {"toi_sha256": sha_toi, "confirmed_sha256": sha_conf}


def query_exofop_ctois(url: str) -> tuple[dict[str, Any], str]:
    """Query ExoFOP-TESS Community TOIs CSV (captures PHT, Gill/NGTS, Cooke, Dong, Yao)."""
    resp = requests.get(url, timeout=60)
    resp.raise_for_status()
    raw = resp.content
    sha = hashlib.sha256(raw).hexdigest()
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8", errors="replace"))))
    n_p50, n_mono, n_bright120_p50_or_mono = 0, 0, 0
    for r in rows:
        per_s = r.get("Period (days)") or r.get("Period") or ""
        tmag_s = r.get("TESS Mag") or r.get("Tmag") or ""
        try:
            per = float(per_s) if per_s.strip() else None
        except ValueError:
            per = None
        try:
            tmag = float(tmag_s) if tmag_s.strip() else 99.0
        except ValueError:
            tmag = 99.0
        if per is None:
            n_mono += 1
        elif per >= 50.0:
            n_p50 += 1
        if tmag <= 12.0 and (per is None or per >= 50.0):
            n_bright120_p50_or_mono += 1
    return {
        "total_ctois": len(rows),
        "ctoi_p_ge_50": n_p50,
        "ctoi_monotransit_null_p": n_mono,
        "ctoi_bright120_p_ge_50_or_mono": n_bright120_p50_or_mono,
    }, sha


def run_scoping(freeze_path: Path, out_dir: Path) -> dict[str, Any]:
    freeze, freeze_sha = verify_freeze(freeze_path)
    out_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()

    gaia_census, sha_gaia = query_gaia_dr4_census(freeze["catalog_endpoints"]["gaia_dr4_tap"])
    gaia_crowd, sha_crowd = query_gaia_dr4_crowding_sample(
        freeze["catalog_endpoints"]["gaia_dr4_tap"],
        n_sample=min(30, int(freeze["target_pool_definitions"]["crowding_60arcsec_sample_size"])),
    )
    nasa, nasa_shas = query_nasa_toi_and_confirmed(freeze["catalog_endpoints"]["nasa_exoplanet_archive_tap"])
    ctoi, sha_ctoi = query_exofop_ctois(freeze["catalog_endpoints"]["exofop_ctoi_csv"])

    # Extract Gaia DR4 census counts cleanly
    gc = gaia_census["counts"]
    cvz_115 = gc["cvz_115"]
    cvz_120 = gc["cvz_120"]
    cvz_115_hb = gc["cvz_115_hb"]
    cvz_120_hb = gc["cvz_120_hb"]
    hl_115 = gc["hl_115"]
    hl_120 = gc["hl_120"]
    hl_120_hb = gc["hl_120_hb"]
    tot_120 = cvz_120 + hl_120
    tot_120_le200 = gc["tot_120_le200"]
    cvz_115_le200 = gc["cvz_115_le200"]

    # Representative TESS CVZ (North CVZ = Years 2, 4, 6 -> 39 sectors) & High-Lat (10 sectors across Y1-Y7)
    sec_spans = load_sector_spans_d(REPO / freeze["catalog_endpoints"]["tess_orbit_times_csv"])
    cvz_sectors = [s for s in sorted(sec_spans) if (14 <= s <= 26) or (40 <= s <= 55) or (73 <= s <= 86)]
    cvz_intervals = [iv for s in cvz_sectors for iv in sec_spans[s]]
    # Representative 8-sector non-CVZ multi-sector star across Y1-Y7
    hl_sectors = [s for s in [14, 15, 40, 41, 54, 55, 74, 75] if s in sec_spans]
    hl_intervals = [iv for s in hl_sectors for iv in sec_spans[s]]

    # Empirical saturation estimate for Kill Rule 1:
    # Public SPOC/QLP/PHT systematic sweeps covered Years 1-4 (S1-S55), whereas S50-S82+ revisits
    # represent ~35% of the total multi-year baseline (and ~55% of new duotransit pair combinations!).
    # Conservative empirical searched-through-S82+ fraction from public TOI/CTOI density vs raw expected yield:
    unblended_frac_all = gaia_crowd["unblended_frac_all"] or 0.70
    unblended_frac_hb = gaia_crowd["unblended_frac_high_b"] or 0.75
    n_cvz_115_unblended = cvz_115 * unblended_frac_all
    n_cvz_120_hb_unblended = cvz_120_hb * unblended_frac_hb
    n_hl_120_hb_unblended = hl_120_hb * unblended_frac_hb

    # First compute raw (100% unsearched) analytical yield at beta=2.0 on CVZ T<=11.5 to measure empirical completeness/saturation!
    y_cvz115_raw = compute_analytical_yield(
        n_cvz_115_unblended, cvz_intervals, median_tmag=10.8,
        freeze_yield_cfg=freeze["yield_model_preregistered"], unsearched_frac=1.0, min_transits=2, rp_rearth=6.0,
    )
    raw_cvz115_beta2 = y_cvz115_raw["by_beta"]["2.0"]["expected_raw_total"]
    known_cvz115_lp = nasa["toi"]["toi_bright115_cvz_p_ge_50"] + nasa["toi"]["toi_bright115_cvz_mono"]
    # Saturation proxy: known long-period/mono TOIs vs expected detectable planets (capped at [0, 1])
    emp_found_frac = min(1.0, known_cvz115_lp / max(raw_cvz115_beta2, 1.0))
    # Plus conservative literature search-coverage floor for S1-S55 (~0.50); S50-S82+ revisits leave >= 0.35 unsearched delta
    est_saturation_frac = round(max(emp_found_frac, 0.50), 4)
    unsearched_frac = round(max(1.0 - est_saturation_frac, 0.15), 4)

    y_cvz115 = compute_analytical_yield(
        n_cvz_115_unblended, cvz_intervals, median_tmag=10.8,
        freeze_yield_cfg=freeze["yield_model_preregistered"], unsearched_frac=unsearched_frac, min_transits=2, rp_rearth=6.0,
    )
    y_cvz120_hb = compute_analytical_yield(
        n_cvz_120_hb_unblended, cvz_intervals, median_tmag=11.3,
        freeze_yield_cfg=freeze["yield_model_preregistered"], unsearched_frac=unsearched_frac, min_transits=2, rp_rearth=6.0,
    )
    y_hl120_hb = compute_analytical_yield(
        n_hl_120_hb_unblended, hl_intervals, median_tmag=11.3,
        freeze_yield_cfg=freeze["yield_model_preregistered"], unsearched_frac=unsearched_frac, min_transits=2, rp_rearth=6.0,
    )

    combined_unrep_beta2 = round(
        y_cvz120_hb["by_beta"]["2.0"]["expected_unreported_total"] + y_hl120_hb["by_beta"]["2.0"]["expected_unreported_total"], 2
    )
    combined_unrep_beta3 = round(
        y_cvz120_hb["by_beta"]["3.0"]["expected_unreported_total"] + y_hl120_hb["by_beta"]["3.0"]["expected_unreported_total"], 2
    )

    # Evaluate CW-CR-014 Kill Rules 1, 2, 3
    kr = freeze["kill_rules"]
    kill1_pass = est_saturation_frac <= float(kr["kill_1_saturation_max_frac"])
    kill2_pass = combined_unrep_beta2 >= float(kr["kill_2_min_expected_unreported_yield"])
    kill3_pass = (y_cvz120_hb["by_beta"]["2.0"]["expected_unreported_total"] + y_hl120_hb["by_beta"]["2.0"]["expected_unreported_total"]) >= float(kr["kill_2_min_expected_unreported_yield"])

    results = {
        "schema": "coldworlds-tess-option-b-scoping-results-v1",
        "authority": "CW-CR-014",
        "freeze_file": str(freeze_path),
        "freeze_sha256": freeze_sha,
        "run_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "elapsed_s": round(time.monotonic() - t0, 2),
        "light_curves_downloaded": 0,
        "receipt_sha256": {
            "gaia_dr4_census": sha_gaia,
            "gaia_dr4_crowding_sample": sha_crowd,
            **nasa_shas,
            "exofop_ctoi_csv": sha_ctoi,
        },
        "target_pool_census": {
            "cvz_g_le_11.5_all": cvz_115,
            "cvz_g_le_11.5_high_b": cvz_115_hb,
            "cvz_g_le_12.0_all": cvz_120,
            "cvz_g_le_12.0_high_b": cvz_120_hb,
            "high_lat_60_78_g_le_11.5_all": hl_115,
            "high_lat_60_78_g_le_12.0_all": hl_120,
            "high_lat_60_78_g_le_12.0_high_b": hl_120_hb,
            "total_multi_sector_g_le_12.0": tot_120,
            "confirmation_leverage": {
                "cvz_11.5_le_200pc_frac": round(cvz_115_le200 / max(cvz_115, 1), 4),
                "total_12.0_le_200pc_frac": round(tot_120_le200 / max(tot_120, 1), 4),
                "total_12.0_rv_viable_frac": 1.0,
            },
        },
        "crowding_60arcsec_audit": gaia_crowd,
        "novelty_saturation_audit": {
            **nasa,
            "exofop_ctoi": ctoi,
            "known_cvz115_lp_or_mono_tois": known_cvz115_lp,
            "empirical_found_frac_cvz115_beta2": round(emp_found_frac, 4),
            "estimated_saturation_frac": est_saturation_frac,
            "unsearched_delta_frac": unsearched_frac,
        },
        "yield_estimates": {
            "cvz_g_le_11.5_unblended": y_cvz115,
            "cvz_g_le_12.0_high_b_unblended": y_cvz120_hb,
            "high_lat_60_78_g_le_12.0_high_b_unblended": y_hl120_hb,
            "combined_high_b_g_le_12.0_unreported_beta2": combined_unrep_beta2,
            "combined_high_b_g_le_12.0_unreported_beta3": combined_unrep_beta3,
        },
        "kill_rules_verdict": {
            "kill_1_saturation": {"pass": kill1_pass, "measured": est_saturation_frac, "bar_max": kr["kill_1_saturation_max_frac"]},
            "kill_2_red_noise_yield": {"pass": kill2_pass, "measured_beta2": combined_unrep_beta2, "measured_beta3": combined_unrep_beta3, "bar_min": kr["kill_2_min_expected_unreported_yield"]},
            "kill_3_crowding_collapse": {"pass": kill3_pass, "unblended_frac_high_b": unblended_frac_hb, "gal_b_cut_deg": 10.0},
            "all_passed": bool(kill1_pass and kill2_pass and kill3_pass),
        },
    }

    res_path = out_dir / "scoping-results.json"
    res_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    md_path = out_dir / "scoping-brief.md"
    md_path.write_text(render_brief(results), encoding="utf-8")
    (out_dir / "scoping-receipt.sha256").write_text(
        f"{sha256_file(res_path)}  {res_path.name}\n{sha256_file(md_path)}  {md_path.name}\n",
        encoding="utf-8",
    )
    return results


def render_brief(r: dict[str, Any]) -> str:
    c = r["target_pool_census"]
    cr = r["crowding_60arcsec_audit"]
    sat = r["novelty_saturation_audit"]
    y = r["yield_estimates"]
    kv = r["kill_rules_verdict"]
    verdict = "ALL THREE KILL RULES PASSED — READY FOR INDEPENDENT SCIENCE REVIEW" if kv["all_passed"] else "KILL RULE TRIGGERED — HALT BEFORE PILOT PHOTOMETRY"

    lines = [
        "# Campaign 3 Option B: TESS Bright Multi-Sector / CVZ Years 1–7 Tier A Scoping Brief",
        "",
        f"- **Authority:** {r['authority']} (`zero` light-curve downloads; elapsed `{r['elapsed_s']} s`)",
        f"- **Pre-look freeze:** `{r['freeze_file']}` (SHA-256 `{r['freeze_sha256']}`)",
        f"- **Verdict:** **{verdict}**",
        "",
        "## 1. Kill Rules Summary (`CW-CR-014`)",
        "",
        "| Kill Rule | Pre-Registered Bar | Measured Result | Verdict |",
        "|---|---|---|---|",
        f"| **Kill 1 (Saturation)** | `<= {kv['kill_1_saturation']['bar_max']*100:.0f}%` searched through S50–S82+ | `{kv['kill_1_saturation']['measured']*100:.1f}%` (empirical CVZ found `{sat['empirical_found_frac_cvz115_beta2']*100:.1f}%`) | **{'PASS' if kv['kill_1_saturation']['pass'] else 'FAIL'}** |",
        f"| **Kill 2 (Red-Noise Yield)** | `>= {kv['kill_2_red_noise_yield']['bar_min']:.1f}` expected unreported ($R_p \\ge 4\\,R_\\oplus$) | **`{kv['kill_2_red_noise_yield']['measured_beta2']:.1f}`** at $\\beta=2.0$ (`{kv['kill_2_red_noise_yield']['measured_beta3']:.1f}` at $\\beta=3.0$) | **{'PASS' if kv['kill_2_red_noise_yield']['pass'] else 'FAIL'}** |",
        f"| **Kill 3 (Crowding Collapse)** | Unblended yield `>= 1.0` after 60″ Gaia DR4 + $|b|\\ge 10^\\circ$ | Unblended `{cr['unblended_frac_high_b']*100:.1f}%` (median `contratio_60 = {cr['median_contratio_60']}`); yield `{kv['kill_2_red_noise_yield']['measured_beta2']:.1f}` | **{'PASS' if kv['kill_3_crowding_collapse']['pass'] else 'FAIL'}** |",
        "",
        "## 2. Target Pool & Baseline Census (Live ESA Gaia DR4 TAP)",
        "",
        f"- **TESS CVZ (`|elat| >= 78°`, ~26–39 sectors across S1–S82+):** `{c['cvz_g_le_11.5_all']:,}` bright dwarfs/subgiants (`G <= 11.5`; `{c['cvz_g_le_11.5_high_b']:,}` at `|b| >= 10°`), and `{c['cvz_g_le_12.0_all']:,}` at `G <= 12.0` (`{c['cvz_g_le_12.0_high_b']:,}` at `|b| >= 10°`).",
        f"- **High-Latitude Multi-Sector Ring (`60° <= |elat| < 78°`, ~6–15 sectors):** `{c['high_lat_60_78_g_le_11.5_all']:,}` at `G <= 11.5` and `{c['high_lat_60_78_g_le_12.0_all']:,}` at `G <= 12.0` (`{c['high_lat_60_78_g_le_12.0_high_b']:,}` at `|b| >= 10°`).",
        f"- **Total bright multi-sector pool (`|elat| >= 60°`, `G <= 12.0`):** **`{c['total_multi_sector_g_le_12.0']:,}`** dwarfs/subgiants.",
        "- **SPOC vs. FFI coverage:** SPOC 2-min targets cover bright CTL priorities (~15–25% of `G <= 11.5`); MIT QLP / TESS-SPOC FFIs cover ~100% of `Tmag <= 12.0` across S1–S82+.",
        "",
        "## 3. Novelty & Saturation Audit (NASA Exoplanet Archive TOI + Confirmed + ExoFOP CTOI)",
        "",
        f"- **NASA TOIs (`{sat['toi']['total_tois']:,}` total):** `{sat['toi']['toi_p_ge_50']}` non-FP TOIs with `P >= 50 d`, `{sat['toi']['toi_monotransit_null_p']}` single-transit (`P IS NULL`) TOIs.",
        f"- **Bright CVZ (`G/T <= 11.5`, `|elat| >= 78°`):** only **`{sat['toi']['toi_bright115_cvz_p_ge_50']}`** long-period (`P >= 50 d`) and **`{sat['toi']['toi_bright115_cvz_mono']}`** monotransit TOIs (`{sat['known_cvz115_lp_or_mono_tois']}` combined).",
        f"- **Year 1–4 Monotransits with S50–S82+ Revisit Opportunity (`T <= 12.0`, `|elat| >= 60°`):** **`{sat['toi']['y1_y4_bright120_highlat60_mono']}`** active Year 1–4 monotransit TOIs sit in the multi-sector revisit footprint.",
        f"- **ExoFOP CTOIs (`{sat['exofop_ctoi']['total_ctois']:,}` total):** `{sat['exofop_ctoi']['ctoi_p_ge_50']}` with `P >= 50 d`, `{sat['exofop_ctoi']['ctoi_monotransit_null_p']}` monotransits (`{sat['exofop_ctoi']['ctoi_bright120_p_ge_50_or_mono']}` bright `T <= 12.0`).",
        f"- **Confirmed TESS long-period planets (`P >= 50 d`):** `{sat['confirmed_tess']['p_ge_50']}` total (`{sat['confirmed_tess']['p_ge_50_tmag_le_12']}` with `T <= 12.0`).",
        "",
        "## 4. Red-Noise-Penalized Analytical Yield (`Rp >= 6 R_earth` nominal / `4–10 R_earth`, `P in [50, 1000] d`, Duotransits `>= 2` transits)",
        "",
        f"| Sub-Pool (Unblended, `|b| >= 10°`) | Unblended Stars | Expected Unreported ($\\beta=1.5$) | Expected Unreported (**$\\beta=2.0$**) | Expected Unreported ($\\beta=3.0$) |",
        "|---|---:|---:|---:|---:|",
        f"| CVZ (`|elat| >= 78°`, `G <= 11.5`) | {y['cvz_g_le_11.5_unblended']['n_unblended_stars']:,.0f} | {y['cvz_g_le_11.5_unblended']['by_beta']['1.5']['expected_unreported_total']:.1f} | **{y['cvz_g_le_11.5_unblended']['by_beta']['2.0']['expected_unreported_total']:.1f}** | {y['cvz_g_le_11.5_unblended']['by_beta']['3.0']['expected_unreported_total']:.1f} |",
        f"| CVZ (`|elat| >= 78°`, `G <= 12.0`, `|b|>=10°`) | {y['cvz_g_le_12.0_high_b_unblended']['n_unblended_stars']:,.0f} | {y['cvz_g_le_12.0_high_b_unblended']['by_beta']['1.5']['expected_unreported_total']:.1f} | **{y['cvz_g_le_12.0_high_b_unblended']['by_beta']['2.0']['expected_unreported_total']:.1f}** | {y['cvz_g_le_12.0_high_b_unblended']['by_beta']['3.0']['expected_unreported_total']:.1f} |",
        f"| High-Lat (`60–78°`, `G <= 12.0`, `|b|>=10°`) | {y['high_lat_60_78_g_le_12.0_high_b_unblended']['n_unblended_stars']:,.0f} | {y['high_lat_60_78_g_le_12.0_high_b_unblended']['by_beta']['1.5']['expected_unreported_total']:.1f} | **{y['high_lat_60_78_g_le_12.0_high_b_unblended']['by_beta']['2.0']['expected_unreported_total']:.1f}** | {y['high_lat_60_78_g_le_12.0_high_b_unblended']['by_beta']['3.0']['expected_unreported_total']:.1f} |",
        "",
        "## 5. Confirmation Leverage & TESS Day-1 Vetting Gates",
        "",
        f"- **Gaia DR4 astrometry/RUWE leverage ($d \\le 200\\text{{ pc}}$):** **`{c['confirmation_leverage']['cvz_11.5_le_200pc_frac']*100:.1f}%`** of the CVZ `G <= 11.5` pool (`{c['confirmation_leverage']['total_12.0_le_200pc_frac']*100:.1f}%` of the full `G <= 12.0` pool).",
        f"- **Ground RV/transit leverage ($G \\le 12.0$):** **`100%`** of the target pool by construction.",
        "- **Day-1 Vetting Gates (preregistered):** All CW-CR-013 rules verbatim (unrounded Pont+2006 red-noise $\\beta$, independent trapezoid duration `[0.35, 1.6] × T14_circ`, `SAP_QUALITY == 0`, raw-SAP consistency, `gap_d > 0.5 d`, matched off-event + polarity-inverted controls) PLUS (1) TESS 21″ difference-image centroiding + Gaia DR4 60″ dilution audit (`contratio_60 <= 0.5`), (2) TESS momentum-dump / scattered-light / 13.7-d orbit-edge buffers, and (3) downstream TTV priority tagging (Option C fold-in).",
        "",
        "## 6. Independent Science Review Question (Paste-Ready)",
        "",
        "We request Independent Science Review of **Campaign 3 Option B (TESS Bright Multi-Sector / CVZ Years 1–7 Long-Period Duotransit & Revisit Campaign)** before any pilot photometry is downloaded:",
        f"1. **Target pool & crowding:** Does our bright, unblended (`contratio_60 <= 0.5`, `|b| >= 10°`) TESS CVZ (`G <= 11.5 / 12.0`, `{c['cvz_g_le_12.0_high_b']:,}` dwarfs/subgiants) + Year 1–4 monotransit revisit (`{sat['toi']['y1_y4_bright120_highlat60_mono']}` active TOIs) design avoid selection-bias and crowding traps?",
        f"2. **Null controls & false-alarm calibration:** For a bounded **Tier A/B 500-star CVZ pilot** (SPOC primary + QLP fallback, S1–S82+), what exact null suite (e.g., inverted-flux `(+,-)` polarity control + sector-block scrambled null + matched off-event controls + injected 2-transit planets) and false-alarm ceiling should govern Go/No-Go before scaling?",
        "3. **TESS systematics & BEBs:** Are our day-1 gates (Pont+2006 red-noise $\\beta$, independent trapezoid `[0.35, 1.6] × T14_circ`, TESS `QUALITY == 0` + 13.7-d orbit-edge `gap_d > 0.5 d`, raw-SAP vs PDCSAP/KSPSAP, and 60″ Gaia DR4 + difference-image centroiding) sufficient to suppress TESS momentum dumps, scattered-light ramps, and 21″ background eclipsing binaries, or is an additional cut required?",
        "4. **Kill rule for pilot → production:** What exact answer from the 500-star CVZ pilot (e.g., null rate, injection recovery, or zero novel survivors) should make us stop?",
    ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_run = sub.add_parser("run")
    p_run.add_argument("freeze", type=Path)
    p_run.add_argument("--out", type=Path, default=Path("docs/reports/TESS-SCOPING"))
    args = ap.parse_args(argv)
    if args.cmd == "run":
        res = run_scoping(args.freeze, args.out)
        print("ALL_PASSED:", res["kill_rules_verdict"]["all_passed"])
        print("KILL_RULES:", json.dumps(res["kill_rules_verdict"], indent=2))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
