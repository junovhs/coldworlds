"""CW-CR-017 Stage 3B Deep Vetting for TOI 2270.01, TOI 2298.01, and TOI 2263.01.

Performs every mandatory Captain & Science deep-vetting check in memory (zero raw FITS saved):
  1. Quantitative TESS TPF difference-image localization (original + revisit + S80 inverted)
  2. Live ESA Gaia DR4 100-arcsec aperture-weighted contaminant test (f_j / F_ap >= delta_obs)
  3. Independent trapezoid midpoint/depth/duration fits + SAP_BKG & detrending sensitivity
  4. Historical SPOC sector alias audit with >=95% local injection recovery requirement
  5. 30-star same-detector (same sector, camera, CCD) common-mode veto

Usage:
  python -m src.phase3b_vetting --out docs/reports/PHASE-3B
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import time
import warnings
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import requests
from astropy.io import fits
from astropy.wcs import WCS
from scipy import optimize

from src.archive_stream import open_fits
from src.phase3a_pilot import BIN_D, bin_lightcurve, enumerate_duotransit_aliases, nearest_gap_d
from src.q20_a1 import compute_red_noise_beta, trapezoid_model
from src.stream_check import list_open_data_keys

TESS_PIXEL_ARCSEC = 21.0
GAIA_TAP = "https://gea.esac.esa.int/tap-server/tap/sync"

TARGETS = [
    {
        "toi": "2270.01",
        "tid": 198178505,
        "tmag": 7.7293,
        "orig_btjd": 1962.984125,
        "orig_dur_h": 4.6288711,
        "orig_depth_ppm": 261.9656,
        "events": [
            {"label": "orig_S24", "sector": 24, "btjd": 1962.984125, "sign": 1},
            {"label": "revisit_S56", "sector": 56, "btjd": 2832.049039, "sign": 1},
            {"label": "revisit_S75", "sector": 75, "btjd": 3353.454757, "sign": 1},
            {"label": "inverted_S80", "sector": 80, "btjd": 3485.860010, "sign": -1},
        ],
        "priority_aliases_d": [173.80875, 86.904375, 57.93625],
    },
    {
        "toi": "2298.01",
        "tid": 229608594,
        "tmag": 11.1919,
        "orig_btjd": 1960.029434,
        "orig_dur_h": 7.6412469,
        "orig_depth_ppm": 1990.1264,
        "events": [
            {"label": "orig_S24", "sector": 24, "btjd": 1960.029434, "sign": 1},
            {"label": "revisit_S56", "sector": 56, "btjd": 2839.487520, "sign": 1},
        ],
        "priority_aliases_d": [879.458086 / n for n in range(1, 18)],
    },
    {
        "toi": "2263.01",
        "tid": 159400561,
        "tmag": 9.7115,
        "orig_btjd": 1708.384365,
        "orig_dur_h": 14.9235889,
        "orig_depth_ppm": 357.7290,
        "events": [
            {"label": "orig_S14", "sector": 14, "btjd": 1708.384365, "sign": 1},
            {"label": "revisit_S75", "sector": 75, "btjd": 3347.446285, "sign": 1},
        ],
        "priority_aliases_d": [1639.06192 / n for n in range(2, 33)],
    },
]


def _tic_path(tid: int) -> str:
    s = f"{tid:016d}"
    return "/".join(s[j:j+4] for j in range(0, 16, 4))


def _find_spoc_keys(tid: int, sector: int) -> tuple[str | None, str | None]:
    rows = list_open_data_keys(f"tess/public/tid/s{sector:04d}/{_tic_path(tid)}/", max_keys=20)
    lc = next((r["key"] for r in rows if r["key"].endswith("_lc.fits")), None)
    tp = next((r["key"] for r in rows if r["key"].endswith("_tp.fits")), None)
    return lc, tp


def _read_spoc_lc(key: str) -> dict[str, Any]:
    with open_fits(key) as buf:
        with fits.open(buf, memmap=False) as hdul:
            h0, h1 = hdul[0].header, hdul[1].header
            d = hdul[1].data
            t = np.asarray(d["TIME"], float)
            q = np.asarray(d["QUALITY"], int)
            pdc = np.asarray(d["PDCSAP_FLUX"], float)
            sap = np.asarray(d["SAP_FLUX"], float)
            bkg = np.asarray(d["SAP_BKG"], float) if "SAP_BKG" in d.names else np.zeros_like(t)
            ok = (q == 0) & np.isfinite(t) & np.isfinite(pdc) & np.isfinite(sap)
            return {
                "key": key,
                "sector": h0.get("SECTOR"),
                "camera": h0.get("CAMERA"),
                "ccd": h0.get("CCD"),
                "ra": float(h0["RA_OBJ"]),
                "dec": float(h0["DEC_OBJ"]),
                "crowdsap": float(h1["CROWDSAP"]) if h1.get("CROWDSAP") is not None else None,
                "time": t[ok],
                "pdc": pdc[ok],
                "sap": sap[ok],
                "bkg": bkg[ok],
            }


def fit_event_detailed(
    t: np.ndarray,
    pdc: np.ndarray,
    sap: np.ndarray,
    bkg: np.ndarray,
    epoch_btjd: float,
    dur_init_d: float,
    sign: int = 1,
    seed: int = 20261215,
) -> dict[str, Any]:
    """Independent trapezoid fit with bootstrap errors, detrending-window sensitivity, and SAP_BKG check."""
    tb, pb, sb = bin_lightcurve(t, pdc, sap)
    _, bb, _ = bin_lightcurve(t, bkg, None)
    in_m = np.abs(tb - epoch_btjd) <= 0.5 * dur_init_d
    oot_m = (np.abs(tb - epoch_btjd) >= 0.75 * dur_init_d) & (np.abs(tb - epoch_btjd) <= 3.0 * dur_init_d)
    if int(in_m.sum()) < 3 or int(oot_m.sum()) < 6:
        return {"status": "insufficient_data"}

    # Background excursion check (SAP_BKG during transit vs OOT)
    bkg_oot_med = float(np.median(bb[oot_m]))
    bkg_oot_sig = float(1.4826 * np.median(np.abs(bb[oot_m] - bkg_oot_med)))
    bkg_in_med = float(np.median(bb[in_m]))
    bkg_sigma = float((bkg_in_med - bkg_oot_med) / max(bkg_oot_sig, 1e-6))

    # Detrending sensitivity across 3 window widths (2.5x, 3.5x, 5.0x)
    sens = {}
    fn = pb / float(np.median(pb[oot_m]))
    box_n = max(3, int(round(dur_init_d / BIN_D)))
    for mult in (2.5, 3.5, 5.0):
        om = (np.abs(tb - epoch_btjd) >= 0.75 * dur_init_d) & (np.abs(tb - epoch_btjd) <= mult * dur_init_d)
        if int(om.sum()) < 6:
            continue
        coef = np.polyfit(tb[om] - epoch_btjd, fn[om], 1)
        resid_oot = fn[om] - np.polyval(coef, tb[om] - epoch_btjd)
        sig1 = float(1.4826 * np.median(np.abs(resid_oot - np.median(resid_oot))))
        beta = compute_red_noise_beta(resid_oot, min(box_n, max(2, len(resid_oot) // 4)))
        depth = float(sign * np.mean(np.polyval(coef, tb[in_m] - epoch_btjd) - fn[in_m]))
        err = beta * sig1 / math.sqrt(int(in_m.sum())) if sig1 > 0 else float("nan")
        sens[f"win_{mult}x"] = {"depth_ppm": round(depth * 1e6, 1), "snr": round(depth / err, 2) if err > 0 else None, "beta": round(beta, 2)}

    # Bootstrap trapezoid fit on 3.0x window
    win_m = np.abs(tb - epoch_btjd) <= max(2.5 * dur_init_d, 0.75)
    dt_w = tb[win_m] - epoch_btjd
    coef = np.polyfit(tb[oot_m] - epoch_btjd, fn[oot_m], 1)
    y_w = 1.0 - sign * (np.polyval(coef, dt_w) - fn[win_m])
    resid_oot = fn[oot_m] - np.polyval(coef, tb[oot_m] - epoch_btjd)
    sig1 = float(1.4826 * np.median(np.abs(resid_oot - np.median(resid_oot))))
    beta = compute_red_noise_beta(resid_oot, min(box_n, max(2, len(resid_oot) // 4)))
    sig_eff = max(sig1 * beta, 1e-6)
    d0 = max(float(sign * np.mean(np.polyval(coef, tb[in_m] - epoch_btjd) - fn[in_m])), 5e-5)

    def _fit(y):
        def res(p):
            return (y - trapezoid_model(dt_w - p[3], p[0], p[1], p[2])) / sig_eff
        lo = [1e-5, max(0.04, 0.25 * dur_init_d), 0.02, -0.5 * dur_init_d]
        hi = [0.5, 3.0 * dur_init_d, 0.48, 0.5 * dur_init_d]
        sol = optimize.least_squares(res, [d0, dur_init_d, 0.15, 0.0], bounds=(lo, hi), max_nfev=250)
        return sol.x

    p_best = _fit(y_w)
    mod_best = trapezoid_model(dt_w - p_best[3], p_best[0], p_best[1], p_best[2])
    rng = np.random.default_rng(seed)
    boots = np.asarray([_fit(mod_best + rng.normal(0.0, sig_eff, size=len(y_w))) for _ in range(25)])
    return {
        "status": "fitted",
        "t0_btjd": round(float(epoch_btjd + p_best[3]), 6),
        "t0_err_d": round(float(max(np.std(boots[:, 3], ddof=1), 1e-4)), 6),
        "depth_ppm": round(float(p_best[0] * 1e6), 1),
        "depth_err_ppm": round(float(max(np.std(boots[:, 0], ddof=1), 1e-6) * 1e6), 1),
        "dur_h": round(float(p_best[1] * 24.0), 2),
        "dur_err_h": round(float(max(np.std(boots[:, 1], ddof=1), 1e-4) * 24.0), 2),
        "ing_frac": round(float(p_best[2]), 3),
        "red_noise_beta": round(beta, 2),
        "sap_bkg_excursion_sigma": round(bkg_sigma, 2),
        "detrending_sensitivity": sens,
    }


def tpf_difference_image_tess(
    tp_key: str,
    epoch_btjd: float,
    dur_d: float,
    target_ra: float,
    target_dec: float,
    sign: int = 1,
    seed: int = 20261215,
    n_mc: int = 40,
) -> dict[str, Any]:
    """Stream TESS SPOC TPF (up to 256 MB in memory, zero disk cache), compute diff = sign*(oot - in), fit 2D Gaussian PSF + WCS sky offset."""
    from urllib.parse import quote
    from src.stream_check import S3_BASE

    buf = io.BytesIO()
    with requests.get(f"{S3_BASE}/{quote(tp_key)}", stream=True, timeout=(10, 90)) as resp:
        resp.raise_for_status()
        for chunk in resp.iter_content(512 * 1024):
            if buf.tell() + len(chunk) > 256 * 1024 * 1024:
                return {"status": "tpf_too_large"}
            buf.write(chunk)
    buf.seek(0)
    with fits.open(buf, memmap=False) as hdul:
        h1 = hdul[1].header
        d = hdul[1].data
        t = np.asarray(d["TIME"], float)
        cube = np.asarray(d["FLUX"], float)
        q = np.asarray(d["QUALITY"], int)
        wcs = WCS(hdul[2].header)
        ap_mask = (np.asarray(hdul[2].data, int) & 2) > 0  # bit 1 = optimal aperture

    ok = (q == 0) & np.isfinite(t) & np.isfinite(cube).any(axis=(1, 2))
    dt = t - epoch_btjd
    half = max(3.0 * dur_d, 1.0)
    inside = ok & (np.abs(dt) <= 0.45 * dur_d)
    before = ok & (dt <= -0.75 * dur_d) & (dt >= -half)
    after = ok & (dt >= 0.75 * dur_d) & (dt <= half)
    if int(inside.sum()) < 5 or int(before.sum()) < 5 or int(after.sum()) < 5:
        return {"status": "insufficient_tpf_cadences", "n_in": int(inside.sum())}

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        im_in = np.nanmean(cube[inside], axis=0)
        oot = 0.5 * (np.nanmean(cube[before], axis=0) + np.nanmean(cube[after], axis=0))
        resid = np.concatenate([cube[before] - np.nanmean(cube[before], axis=0),
                                cube[after] - np.nanmean(cube[after], axis=0)], axis=0)
        sig = 1.4826 * np.nanmedian(np.abs(resid - np.nanmedian(resid, axis=0)), axis=0)

    diff = sign * (oot - im_in)
    var = (sig ** 2) * (1.0 / int(inside.sum()) + 1.0 / int((before | after).sum()))
    ny, nx = diff.shape
    yy, xx = np.mgrid[0:ny, 0:nx]

    # Target pixel position from WCS
    t_col, t_row = wcs.world_to_pixel_values(target_ra, target_dec)
    t_col, t_row = float(t_col), float(t_row)

    # Peak pixel in difference image inside 4 pixels of target
    near_m = ((xx - t_col) ** 2 + (yy - t_row) ** 2) <= 16.0
    diff_safe = np.where(near_m & np.isfinite(diff), diff, -np.inf)
    pr, pc = np.unravel_index(int(np.argmax(diff_safe)), diff.shape)
    fit_mask = ((xx - pc) ** 2 + (yy - pr) ** 2) <= 9.0

    def _fit_gauss(im, c0, r0):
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
        lo = [max(0.0, c0 - 3.0), max(0.0, r0 - 3.0), 0.0, 0.3, 0.3, -np.inf]
        hi = [min(nx - 1.0, c0 + 3.0), min(ny - 1.0, r0 + 3.0), np.inf, 3.0, 3.0, np.inf]
        try:
            sol = optimize.least_squares(res, [float(c0), float(r0), amp0, 1.0, 1.0, bg0], bounds=(lo, hi), max_nfev=250)
        except Exception:
            return None
        if not sol.success or sol.x[2] <= 0:
            return None
        return float(sol.x[0]), float(sol.x[1]), float(sol.x[2])

    o_fit = _fit_gauss(oot, t_col, t_row)
    d_fit = _fit_gauss(diff, pc, pr)
    if o_fit is None or d_fit is None:
        return {"status": "psf_fit_failed", "peak_diff_pix_from_target": round(math.hypot(pc - t_col, pr - t_row), 2)}

    rng = np.random.default_rng(seed)
    sd = np.sqrt(np.where(np.isfinite(var) & (var > 0), var, 0.0))
    sims = []
    for _ in range(n_mc):
        sf = _fit_gauss(diff + rng.normal(0.0, 1.0, diff.shape) * sd, d_fit[0], d_fit[1])
        if sf is not None:
            sims.append(sf[:2])
    if len(sims) < 10:
        return {"status": "mc_failed"}
    sims_arr = np.asarray(sims)
    ec = float(max(np.std(sims_arr[:, 0], ddof=1), 0.02))  # 0.02 pix systematic floor (~0.42")
    er = float(max(np.std(sims_arr[:, 1], ddof=1), 0.02))

    # Offset relative to WCS target position AND relative to OOT PSF centroid
    dc_wcs, dr_wcs = d_fit[0] - t_col, d_fit[1] - t_row
    dc_oot, dr_oot = d_fit[0] - o_fit[0], d_fit[1] - o_fit[1]
    off_wcs_arcsec = math.hypot(dc_wcs, dr_wcs) * TESS_PIXEL_ARCSEC
    off_oot_arcsec = math.hypot(dc_oot, dr_oot) * TESS_PIXEL_ARCSEC
    sig_wcs = math.sqrt((dc_wcs / ec) ** 2 + (dr_wcs / er) ** 2)
    sig_oot = math.sqrt((dc_oot / ec) ** 2 + (dr_oot / er) ** 2)
    diff_ra, diff_dec = wcs.pixel_to_world_values(d_fit[0], d_fit[1])

    # Check if peak diff pixel is inside optimal aperture
    peak_in_aperture = bool(ap_mask[int(round(d_fit[1])), int(round(d_fit[0]))]) if (0 <= round(d_fit[1]) < ny and 0 <= round(d_fit[0]) < nx) else False

    return {
        "status": "measured",
        "key": tp_key,
        "n_in": int(inside.sum()),
        "diff_ra_deg": round(float(diff_ra), 6),
        "diff_dec_deg": round(float(diff_dec), 6),
        "offset_from_wcs_arcsec": round(off_wcs_arcsec, 2),
        "offset_from_wcs_sigma": round(sig_wcs, 2),
        "offset_from_oot_arcsec": round(off_oot_arcsec, 2),
        "offset_from_oot_sigma": round(sig_oot, 2),
        "err_arcsec": round(math.hypot(ec, er) * TESS_PIXEL_ARCSEC / math.sqrt(2.0), 2),
        "peak_in_aperture": peak_in_aperture,
    }


def query_gaia_contaminants(ra: float, dec: float, depth_obs: float) -> dict[str, Any]:
    """Query Gaia DR4 within 100 arcsec and compute aperture-weighted flux fraction f_j / F_ap."""
    q = (
        f"SELECT source_id, ra, dec, phot_g_mean_mag, ruwe, parallax, "
        f"DISTANCE(POINT('ICRS',ra,dec),POINT('ICRS',{ra:.6f},{dec:.6f}))*3600.0 AS sep_arcsec "
        f"FROM gaiadr4.gaia_source "
        f"WHERE 1=CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',{ra:.6f},{dec:.6f},0.0277778)) "
        f"AND phot_g_mean_mag IS NOT NULL ORDER BY sep_arcsec"
    )
    resp = requests.get(GAIA_TAP, params={"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": q}, timeout=60)
    resp.raise_for_status()
    rows = list(csv.DictReader(io.StringIO(resp.text)))
    if not rows:
        return {"status": "empty"}
    tgt = rows[0]
    g0 = float(tgt["phot_g_mean_mag"])
    # Gaussian PSF throughput weight inside 2-pixel (42") aperture: w(sep) = exp(-0.5 * (sep / 25")^2)
    fluxes = []
    for r in rows:
        sep = float(r["sep_arcsec"])
        gm = float(r["phot_g_mean_mag"])
        f_rel = 10.0 ** (-0.4 * (gm - g0))
        w_ap = math.exp(-0.5 * (sep / 25.0) ** 2)
        fluxes.append((r, sep, gm, f_rel * w_ap))
    f_tot = sum(x[3] for x in fluxes)
    viable = []
    for r, sep, gm, f_w in fluxes[1:]:
        frac = f_w / f_tot
        if frac >= depth_obs:
            viable.append({
                "source_id": r["source_id"],
                "sep_arcsec": round(sep, 2),
                "gmag": round(gm, 2),
                "delta_g": round(gm - g0, 2),
                "ap_flux_frac": round(frac, 5),
                "min_eb_depth_pct": round(100.0 * depth_obs / frac, 1),
                "ra": round(float(r["ra"]), 6),
                "dec": round(float(r["dec"]), 6),
            })
    return {
        "status": "resolved",
        "target_source_id": tgt["source_id"],
        "target_gmag": round(g0, 3),
        "target_ruwe": round(float(tgt["ruwe"]), 3) if tgt.get("ruwe") else None,
        "n_sources_100arcsec": len(rows),
        "n_viable_contaminants": len(viable),
        "top_viable_contaminants": viable[:10],
    }


def same_detector_common_mode(sector: int, camera: int, ccd: int, epoch_btjd: float, dur_d: float, target_tid: int, sign: int = 1) -> dict[str, Any]:
    """Sample 30 comparison stars on the exact same sector/camera/CCD and measure >=3-sigma same-sign excursions."""
    # List SPOC keys in the same sector (sampling across 4 prefixes to find >=30 matching camera/CCD stars fast)
    rows = list_open_data_keys(f"tess/public/tid/s{sector:04d}/0000/", max_keys=400)
    lc_keys = [r["key"] for r in rows if r["key"].endswith("_lc.fits") and f"{target_tid:016d}" not in r["key"]]
    if len(lc_keys) < 60:
        rows2 = list_open_data_keys(f"tess/public/tid/s{sector:04d}/0000/0001/", max_keys=400)
        lc_keys += [r["key"] for r in rows2 if r["key"].endswith("_lc.fits")]

    def _check_comp(k):
        try:
            with open_fits(k) as buf:
                with fits.open(buf, memmap=False) as hdul:
                    h0 = hdul[0].header
                    if h0.get("CAMERA") != camera or h0.get("CCD") != ccd:
                        return None
                    d = hdul[1].data
                    t = np.asarray(d["TIME"], float)
                    q = np.asarray(d["QUALITY"], int)
                    pdc = np.asarray(d["PDCSAP_FLUX"], float)
                    ok = (q == 0) & np.isfinite(t) & np.isfinite(pdc)
                    t, pdc = t[ok], pdc[ok]
        except Exception:
            return None
        tb, pb, _ = bin_lightcurve(t, pdc, None)
        in_m = np.abs(tb - epoch_btjd) <= 0.5 * dur_d
        oot_m = (np.abs(tb - epoch_btjd) >= 0.75 * dur_d) & (np.abs(tb - epoch_btjd) <= 3.0 * dur_d)
        if int(in_m.sum()) < 3 or int(oot_m.sum()) < 6:
            return None
        fn = pb / float(np.median(pb[oot_m]))
        coef = np.polyfit(tb[oot_m] - epoch_btjd, fn[oot_m], 1)
        resid = fn[oot_m] - np.polyval(coef, tb[oot_m] - epoch_btjd)
        sig1 = float(1.4826 * np.median(np.abs(resid - np.median(resid))))
        box_n = max(3, int(round(dur_d / BIN_D)))
        beta = compute_red_noise_beta(resid, min(box_n, max(2, len(resid) // 4)))
        depth = float(sign * np.mean(np.polyval(coef, tb[in_m] - epoch_btjd) - fn[in_m]))
        err = beta * sig1 / math.sqrt(int(in_m.sum())) if sig1 > 0 else float("nan")
        snr = depth / err if (err > 0 and math.isfinite(err)) else 0.0
        return round(float(snr), 2)

    snrs = []
    # Check in batches of 40 until we get 30 matching camera/CCD stars (cap at 240 files)
    for start in range(0, min(len(lc_keys), 240), 40):
        batch = lc_keys[start : start + 40]
        with ThreadPoolExecutor(max_workers=8) as ex:
            for val in ex.map(_check_comp, batch):
                if val is not None:
                    snrs.append(val)
        if len(snrs) >= 30:
            break
    snrs = snrs[:30]
    n_ge3 = sum(1 for x in snrs if x >= 3.0)
    return {
        "n_same_detector_stars": len(snrs),
        "n_ge_3sigma_same_sign": n_ge3,
        "veto_triggered_ge_3": bool(n_ge3 >= 3),
        "max_comp_snr": max(snrs) if snrs else None,
    }


def check_historical_aliases(tid: int, orig_btjd: float, dur_d: float, depth_obs: float, aliases_d: list[float], sectors_to_check: list[int]) -> list[dict[str, Any]]:
    """Stream available historical SPOC sectors and test predicted transit windows + 20-trial local injection recovery."""
    sec_data = {}
    for s in sectors_to_check:
        lc_k, _ = _find_spoc_keys(tid, s)
        if lc_k:
            try:
                sec_data[s] = _read_spoc_lc(lc_k)
            except Exception:
                continue

    rng = np.random.default_rng(tid)
    out = []
    for p in aliases_d[:8]:  # check top 8 longest/priority aliases in detail
        windows = []
        eliminated = False
        for s, rec in sorted(sec_data.items()):
            t = rec["time"]
            if len(t) < 50:
                continue
            t_min, t_max = float(t.min()), float(t.max())
            n_lo = int(math.ceil((t_min - orig_btjd) / p))
            n_hi = int(math.floor((t_max - orig_btjd) / p))
            for n in range(n_lo, n_hi + 1):
                if n == 0:
                    continue
                ep = orig_btjd + n * p
                if abs(ep - orig_btjd) < 1.0:
                    continue
                if t_min + 0.5 <= ep <= t_max - 0.5:
                    tb, pb, _ = bin_lightcurve(t, rec["pdc"], None)
                    in_m = np.abs(tb - ep) <= 0.5 * dur_d
                    oot_m = (np.abs(tb - ep) >= 0.75 * dur_d) & (np.abs(tb - ep) <= 3.0 * dur_d)
                    cov = min(1.0, int(in_m.sum()) / max(1.0, dur_d / BIN_D))
                    if cov < 0.8 or int(oot_m.sum()) < 6:
                        continue
                    fn = pb / float(np.median(pb[oot_m]))
                    coef = np.polyfit(tb[oot_m] - ep, fn[oot_m], 1)
                    resid = fn[oot_m] - np.polyval(coef, tb[oot_m] - ep)
                    sig1 = float(1.4826 * np.median(np.abs(resid - np.median(resid))))
                    box_n = max(3, int(round(dur_d / BIN_D)))
                    beta = compute_red_noise_beta(resid, min(box_n, max(2, len(resid) // 4)))
                    depth = float(np.mean(np.polyval(coef, tb[in_m] - ep) - fn[in_m]))
                    err = beta * sig1 / math.sqrt(int(in_m.sum())) if sig1 > 0 else float("nan")
                    snr = depth / err if (err > 0 and math.isfinite(err)) else 0.0

                    # 20-trial local injection recovery at depth_obs across nearby OOT epochs
                    hits = 0
                    cands = [float(x) for x in tb[15:-15:5] if abs(float(x) - ep) > 2.0 * dur_d and nearest_gap_d(tb, float(x)) > 0.6]
                    n_inj = min(20, len(cands))
                    for iep in rng.choice(cands, size=n_inj, replace=False) if n_inj > 0 else []:
                        im = np.abs(tb - iep) <= 0.5 * dur_d
                        om = (np.abs(tb - iep) >= 0.75 * dur_d) & (np.abs(tb - iep) <= 3.0 * dur_d)
                        if int(im.sum()) < 3 or int(om.sum()) < 6:
                            continue
                        y_inj = fn * trapezoid_model(tb - iep, depth_obs, dur_d, 0.12)
                        c_i = np.polyfit(tb[om] - iep, y_inj[om], 1)
                        d_i = float(np.mean(np.polyval(c_i, tb[im] - iep) - y_inj[im]))
                        if (d_i / err) >= 5.0:
                            hits += 1
                    rec_rate = hits / max(n_inj, 1)
                    if snr < 3.0 and rec_rate >= 0.95:
                        eliminated = True
                    windows.append({
                        "sector": s,
                        "cycle_n": n,
                        "epoch_btjd": round(ep, 4),
                        "snr": round(snr, 2),
                        "depth_ppm": round(depth * 1e6, 1),
                        "local_inj_recovery": round(rec_rate, 3),
                    })
        out.append({"period_d": round(p, 5), "n_covered_windows": len(windows), "eliminated_ge_95pct_inj": eliminated, "windows": windows[:6]})
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=Path("docs/reports/PHASE-3B"))
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()

    dossiers = []
    for tgt in TARGETS:
        toi, tid = tgt["toi"], tgt["tid"]
        dur_d = tgt["orig_dur_h"] / 24.0
        depth_obs = tgt["orig_depth_ppm"] * 1e-6
        print(f"\n=== STAGE 3B VETTING: TOI {toi} (TIC {tid}) ===", flush=True)

        ev_results = []
        target_ra, target_dec = None, None
        for ev in tgt["events"]:
            sec, ep, sign = ev["sector"], ev["btjd"], ev["sign"]
            lc_k, tp_k = _find_spoc_keys(tid, sec)
            if not lc_k:
                ev_results.append({**ev, "status": "no_spoc_lc"})
                continue
            lc = _read_spoc_lc(lc_k)
            target_ra, target_dec = lc["ra"], lc["dec"]
            fit = fit_event_detailed(lc["time"], lc["pdc"], lc["sap"], lc["bkg"], ep, dur_d, sign=sign)
            tpf = tpf_difference_image_tess(tp_k, ep, dur_d, target_ra, target_dec, sign=sign) if tp_k else {"status": "no_tpf"}
            cm = same_detector_common_mode(sec, lc["camera"], lc["ccd"], ep, dur_d, tid, sign=sign)
            print(f"  {ev['label']} (S{sec}, Cam{lc['camera']} CCD{lc['ccd']}): fit={fit.get('depth_ppm')}ppm, {fit.get('dur_h')}h, t0={fit.get('t0_btjd')}+/-{fit.get('t0_err_d')} | TPF={tpf.get('status')} off_wcs={tpf.get('offset_from_wcs_arcsec')}\" ({tpf.get('offset_from_wcs_sigma')}sig) off_oot={tpf.get('offset_from_oot_arcsec')}\" ({tpf.get('offset_from_oot_sigma')}sig) | CM={cm['n_ge_3sigma_same_sign']}/{cm['n_same_detector_stars']} | bkg={fit.get('sap_bkg_excursion_sigma')}sig", flush=True)
            ev_results.append({**ev, "camera": lc["camera"], "ccd": lc["ccd"], "crowdsap": lc["crowdsap"], "fit": fit, "tpf": tpf, "common_mode": cm})

        gaia = query_gaia_contaminants(target_ra, target_dec, depth_obs) if target_ra is not None else {"status": "no_coords"}
        print(f"  Gaia DR4 100\": RUWE={gaia.get('target_ruwe')}, sources={gaia.get('n_sources_100arcsec')}, viable_contaminants={gaia.get('n_viable_contaminants')}", flush=True)

        # Historical alias check across representative historical sectors
        hist_secs = [14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 40, 41, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86]
        # Only check sectors where we know the star was observed (check S14..S26 + S47..S60 + S75..S86 via quick check)
        aliases = check_historical_aliases(tid, tgt["orig_btjd"], dur_d, depth_obs, tgt["priority_aliases_d"], hist_secs)
        for al in aliases[:5]:
            print(f"  Alias P={al['period_d']:.3f} d: {al['n_covered_windows']} covered windows, eliminated_95pct={al['eliminated_ge_95pct_inj']}", flush=True)

        dossiers.append({
            "toi": toi,
            "tid": tid,
            "tmag": tgt["tmag"],
            "gaia_dr4_100arcsec": gaia,
            "events": ev_results,
            "historical_aliases": aliases,
        })

    out_data = {
        "schema": "coldworlds-phase3b-vetting-v1",
        "authority": "CW-CR-017 (Q24)",
        "run_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "elapsed_s": round(time.monotonic() - t0, 2),
        "dossiers": dossiers,
    }
    js = args.out / "phase3b-results.json"
    js.write_text(json.dumps(out_data, indent=2) + "\n", encoding="utf-8")
    print(f"\nDONE in {out_data['elapsed_s']}s -> {js}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
