"""CW-CR-018: Bounded 10-minute Tier A Quarantine Investigation for TOI 2298.01 (TIC 229608594).

Executes all four Captain orders strictly in memory (zero raw FITS saved):
  Order A: Individually inspect the exact 3 flagged S56 Cam4 CCD2 comparison stars (>=3-sigma)
  Order B: Investigate the S83 146.57667 d prediction (BTJD 3572.37333): TPF localization,
           SAP/PDCSAP/detrending, timing residual, and S83 30-star same-detector common-mode
  Order C: Inspect S56 spacecraft systematics (QUALITY bitmask, momentum dumps, background,
           pointing/centroids) around BTJD 2839.4875
  Order D: Complete alias accounting for all n = 1..17 (879.458 / n in [50, 1000] d)
"""

from __future__ import annotations

import hashlib
import json
import math
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
import astropy.units as u

from src.archive_stream import open_fits
from src.phase3a_pilot import BIN_D, bin_lightcurve
from src.phase3b_vetting import (
    _find_spoc_keys,
    _read_spoc_lc,
    check_historical_aliases,
    fit_event_detailed,
    tpf_difference_image_tess,
)
from src.q20_a1 import compute_red_noise_beta
from src.stream_check import list_open_data_keys

TID = 229608594
ORIG_BTJD = 1960.034223
S56_BTJD = 2839.487489
S83_PRED_BTJD = 3572.37333  # pre-existing nominal 146.57667 d prediction (preserved before fitting)
DUR_D = 7.37 / 24.0
DEPTH_OBS = 1609e-6


def order_a_inspect_s56_comparison_stars(target_ra: float, target_dec: float) -> dict[str, Any]:
    """Deterministically reproduce the exact 30 S56 Cam4 CCD2 comparison stars and inspect the >=3-sigma hits."""
    keys = []
    for pfx in [
        "tess/public/tid/s0056/0000/0002/29",
        "tess/public/tid/s0056/0000/0002/30",
        "tess/public/tid/s0056/0000/0002/31",
        "tess/public/tid/s0056/0000/0002/32",
        "tess/public/tid/s0056/0000/0002/33",
    ]:
        rows = list_open_data_keys(pfx, max_keys=200)
        keys += [r["key"] for r in rows if r["key"].endswith("_lc.fits") and "0000000229608594" not in r["key"]]

    tgt_coord = SkyCoord(ra=target_ra * u.deg, dec=target_dec * u.deg)

    def _inspect_one(k: str) -> dict[str, Any] | None:
        try:
            with open_fits(k) as buf:
                with fits.open(buf, memmap=False) as hdul:
                    h0 = hdul[0].header
                    if h0.get("CAMERA") != 4 or h0.get("CCD") != 2:
                        return None
                    d = hdul[1].data
                    t = np.asarray(d["TIME"], float)
                    q = np.asarray(d["QUALITY"], int)
                    pdc = np.asarray(d["PDCSAP_FLUX"], float)
                    sap = np.asarray(d["SAP_FLUX"], float)
                    bkg = np.asarray(d["SAP_BKG"], float) if "SAP_BKG" in d.names else np.zeros_like(t)
                    c1 = np.asarray(d["MOM_CENTR1"], float) if "MOM_CENTR1" in d.names else np.full_like(t, np.nan)
                    c2 = np.asarray(d["MOM_CENTR2"], float) if "MOM_CENTR2" in d.names else np.full_like(t, np.nan)
                    ok = (q == 0) & np.isfinite(t) & np.isfinite(pdc) & np.isfinite(sap)
                    t, pdc, sap, bkg, c1, c2 = t[ok], pdc[ok], sap[ok], bkg[ok], c1[ok], c2[ok]
                    tic = int(h0["TICID"])
                    ra, dec = float(h0["RA_OBJ"]), float(h0["DEC_OBJ"])
                    tmag = float(h0["TESSMAG"]) if h0.get("TESSMAG") is not None else None
        except Exception:
            return None

        tb, pb, sb = bin_lightcurve(t, pdc, sap)
        _, bb, _ = bin_lightcurve(t, bkg, None)
        in_m = np.abs(tb - S56_BTJD) <= 0.5 * DUR_D
        oot_m = (np.abs(tb - S56_BTJD) >= 0.75 * DUR_D) & (np.abs(tb - S56_BTJD) <= 3.0 * DUR_D)
        if int(in_m.sum()) < 3 or int(oot_m.sum()) < 6:
            return None

        fn = pb / float(np.median(pb[oot_m]))
        coef = np.polyfit(tb[oot_m] - S56_BTJD, fn[oot_m], 1)
        resid = fn[oot_m] - np.polyval(coef, tb[oot_m] - S56_BTJD)
        sig1 = float(1.4826 * np.median(np.abs(resid - np.median(resid))))
        box_n = max(3, int(round(DUR_D / BIN_D)))
        beta = compute_red_noise_beta(resid, min(box_n, max(2, len(resid) // 4)))
        depth = float(np.mean(np.polyval(coef, tb[in_m] - S56_BTJD) - fn[in_m]))
        err = beta * sig1 / math.sqrt(int(in_m.sum())) if sig1 > 0 else float("nan")
        pdc_snr = float(depth / err) if (err > 0 and math.isfinite(err)) else 0.0

        # Raw SAP SNR at exact same epoch
        sfn = sb / float(np.median(sb[oot_m]))
        scoef = np.polyfit(tb[oot_m] - S56_BTJD, sfn[oot_m], 1)
        sresid = sfn[oot_m] - np.polyval(scoef, tb[oot_m] - S56_BTJD)
        ssig1 = float(1.4826 * np.median(np.abs(sresid - np.median(sresid))))
        sbeta = compute_red_noise_beta(sresid, min(box_n, max(2, len(sresid) // 4)))
        sdepth = float(np.mean(np.polyval(scoef, tb[in_m] - S56_BTJD) - sfn[in_m]))
        serr = sbeta * ssig1 / math.sqrt(int(in_m.sum())) if ssig1 > 0 else float("nan")
        sap_snr = float(sdepth / serr) if (serr > 0 and math.isfinite(serr)) else 0.0

        # Full-sector scatter (is this star a strong periodic/rotational variable?)
        glob_std_ppm = float(np.std(pb / np.median(pb) - 1.0) * 1e6)
        # Peak minimum time within ±1.5 d of S56_BTJD
        near = np.abs(tb - S56_BTJD) <= 1.5
        t_min_local = float(tb[near][np.argmin(fn[near])]) if near.any() else S56_BTJD
        # Background & centroid excursion
        bkg_med = float(np.median(bb[oot_m]))
        bkg_sig = float(1.4826 * np.median(np.abs(bb[oot_m] - bkg_med)))
        bkg_ex = float((np.median(bb[in_m]) - bkg_med) / max(bkg_sig, 1e-6))

        sep_deg = float(tgt_coord.separation(SkyCoord(ra=ra * u.deg, dec=dec * u.deg)).deg)
        return {
            "tic": tic,
            "tmag": round(tmag, 2) if tmag else None,
            "ra": round(ra, 5),
            "dec": round(dec, 5),
            "sep_deg_from_2298": round(sep_deg, 3),
            "pdc_depth_ppm": round(depth * 1e6, 1),
            "pdc_snr": round(pdc_snr, 2),
            "sap_depth_ppm": round(sdepth * 1e6, 1),
            "sap_snr": round(sap_snr, 2),
            "red_noise_beta": round(beta, 2),
            "sector_rms_ppm": round(glob_std_ppm, 1),
            "local_min_btjd": round(t_min_local, 4),
            "dt_min_from_2298_h": round((t_min_local - S56_BTJD) * 24.0, 2),
            "sap_bkg_sigma": round(bkg_ex, 2),
        }

    all_30 = []
    for i in range(0, min(len(keys), 300), 50):
        with ThreadPoolExecutor(max_workers=10) as ex:
            for v in ex.map(_inspect_one, keys[i : i + 50]):
                if v is not None:
                    all_30.append(v)
        if len(all_30) >= 30:
            break
    all_30 = all_30[:30]
    flagged = [x for x in all_30 if x["pdc_snr"] >= 3.0]
    return {
        "n_same_detector_stars": len(all_30),
        "n_flagged_ge_3sigma": len(flagged),
        "flagged_stars": flagged,
        "all_30_snrs_sorted_desc": sorted([x["pdc_snr"] for x in all_30], reverse=True)[:10],
    }


def order_b_investigate_s83(target_ra: float, target_dec: float) -> dict[str, Any]:
    """Investigate S83 pre-existing prediction (3572.37333 BTJD): photometry, TPF localization, and S83 30-star common-mode."""
    lc_k, tp_k = _find_spoc_keys(TID, 83)
    if not lc_k:
        return {"status": "no_s83_spoc_lc"}
    lc = _read_spoc_lc(lc_k)
    fit = fit_event_detailed(lc["time"], lc["pdc"], lc["sap"], lc["bkg"], S83_PRED_BTJD, DUR_D, sign=1)
    tpf = tpf_difference_image_tess(tp_k, S83_PRED_BTJD, DUR_D, target_ra, target_dec, sign=1) if tp_k else {"status": "no_s83_tpf"}

    # Raw SAP SNR at predicted epoch
    tb, pb, sb = bin_lightcurve(lc["time"], lc["pdc"], lc["sap"])
    in_m = np.abs(tb - S83_PRED_BTJD) <= 0.5 * DUR_D
    oot_m = (np.abs(tb - S83_PRED_BTJD) >= 0.75 * DUR_D) & (np.abs(tb - S83_PRED_BTJD) <= 3.0 * DUR_D)
    sfn = sb / float(np.median(sb[oot_m]))
    scoef = np.polyfit(tb[oot_m] - S83_PRED_BTJD, sfn[oot_m], 1)
    sresid = sfn[oot_m] - np.polyval(scoef, tb[oot_m] - S83_PRED_BTJD)
    ssig1 = float(1.4826 * np.median(np.abs(sresid - np.median(sresid))))
    box_n = max(3, int(round(DUR_D / BIN_D)))
    sbeta = compute_red_noise_beta(sresid, min(box_n, max(2, len(sresid) // 4)))
    sdepth = float(np.mean(np.polyval(scoef, tb[in_m] - S83_PRED_BTJD) - sfn[in_m]))
    serr = sbeta * ssig1 / math.sqrt(int(in_m.sum()))
    sap_snr = float(sdepth / serr) if serr > 0 else 0.0

    # S83 30-star same-detector check
    keys = []
    for pfx in [
        "tess/public/tid/s0083/0000/0002/29",
        "tess/public/tid/s0083/0000/0002/30",
        "tess/public/tid/s0083/0000/0002/31",
        "tess/public/tid/s0083/0000/0002/32",
    ]:
        rows = list_open_data_keys(pfx, max_keys=200)
        keys += [r["key"] for r in rows if r["key"].endswith("_lc.fits") and "0000000229608594" not in r["key"]]

    cam, ccd = lc["camera"], lc["ccd"]
    def _chk83(k):
        try:
            with open_fits(k) as buf:
                with fits.open(buf, memmap=False) as hdul:
                    h0 = hdul[0].header
                    if h0.get("CAMERA") != cam or h0.get("CCD") != ccd:
                        return None
                    d = hdul[1].data
                    t = np.asarray(d["TIME"], float)
                    q = np.asarray(d["QUALITY"], int)
                    pdc = np.asarray(d["PDCSAP_FLUX"], float)
                    ok = (q == 0) & np.isfinite(t) & np.isfinite(pdc)
                    t, pdc = t[ok], pdc[ok]
        except Exception:
            return None
        tb2, pb2, _ = bin_lightcurve(t, pdc, None)
        im = np.abs(tb2 - S83_PRED_BTJD) <= 0.5 * DUR_D
        om = (np.abs(tb2 - S83_PRED_BTJD) >= 0.75 * DUR_D) & (np.abs(tb2 - S83_PRED_BTJD) <= 3.0 * DUR_D)
        if int(im.sum()) < 3 or int(om.sum()) < 6:
            return None
        fn = pb2 / float(np.median(pb2[om]))
        c = np.polyfit(tb2[om] - S83_PRED_BTJD, fn[om], 1)
        r = fn[om] - np.polyval(c, tb2[om] - S83_PRED_BTJD)
        s1 = float(1.4826 * np.median(np.abs(r - np.median(r))))
        b = compute_red_noise_beta(r, min(box_n, max(2, len(r) // 4)))
        dep = float(np.mean(np.polyval(c, tb2[im] - S83_PRED_BTJD) - fn[im]))
        e = b * s1 / math.sqrt(int(im.sum()))
        return round(float(dep / e), 2) if (e > 0 and math.isfinite(e)) else 0.0

    snrs = []
    for i in range(0, min(len(keys), 250), 50):
        with ThreadPoolExecutor(max_workers=10) as ex:
            for v in ex.map(_chk83, keys[i : i + 50]):
                if v is not None:
                    snrs.append(v)
        if len(snrs) >= 30:
            break
    snrs = snrs[:30]
    residual_d = round(fit["t0_btjd"] - S83_PRED_BTJD, 5) if fit.get("status") == "fitted" else None

    return {
        "sector": 83,
        "camera": cam,
        "ccd": ccd,
        "crowdsap": lc["crowdsap"],
        "predicted_btjd_pre_fit": S83_PRED_BTJD,
        "timing_residual_d": residual_d,
        "fit": fit,
        "sap_depth_ppm": round(sdepth * 1e6, 1),
        "sap_snr": round(sap_snr, 2),
        "tpf": tpf,
        "s83_common_mode": {
            "n_same_detector_stars": len(snrs),
            "n_ge_3sigma_same_sign": sum(1 for x in snrs if x >= 3.0),
            "max_comp_snr": max(snrs) if snrs else None,
        },
    }


def order_c_s56_spacecraft_diagnostics() -> dict[str, Any]:
    """Inspect S56 QUALITY bitmask flags, momentum dumps (bit 5), straylight (bit 12), pointing, and background around BTJD 2839.49."""
    lc_k, _ = _find_spoc_keys(TID, 56)
    with open_fits(lc_k) as buf:
        with fits.open(buf, memmap=False) as hdul:
            d = hdul[1].data
            t = np.asarray(d["TIME"], float)
            q = np.asarray(d["QUALITY"], int)
            bkg = np.asarray(d["SAP_BKG"], float)
            pc1 = np.asarray(d["POS_CORR1"], float) if "POS_CORR1" in d.names else np.full_like(t, np.nan)
            pc2 = np.asarray(d["POS_CORR2"], float) if "POS_CORR2" in d.names else np.full_like(t, np.nan)
            mc1 = np.asarray(d["MOM_CENTR1"], float) if "MOM_CENTR1" in d.names else np.full_like(t, np.nan)
            mc2 = np.asarray(d["MOM_CENTR2"], float) if "MOM_CENTR2" in d.names else np.full_like(t, np.nan)

    win = np.isfinite(t) & (np.abs(t - S56_BTJD) <= 2.0)
    in_tr = np.isfinite(t) & (np.abs(t - S56_BTJD) <= 0.5 * DUR_D)
    oot = win & (np.abs(t - S56_BTJD) >= 0.75 * DUR_D) & (q == 0)

    # Check bit 5 (32 = Reaction Wheel Desaturation / momentum dump), bit 6 (64 = coarse point), bit 12 (2048 = straylight)
    desat_times = t[win & ((q & 32) > 0)]
    nearest_desat_d = float(np.min(np.abs(desat_times - S56_BTJD))) if len(desat_times) else None
    n_q_nonzero_in = int((q[in_tr] != 0).sum())
    n_tot_in = int(in_tr.sum())

    def _shift_sig(arr):
        v_in = arr[in_tr & (q == 0) & np.isfinite(arr)]
        v_oot = arr[oot & np.isfinite(arr)]
        if len(v_in) < 5 or len(v_oot) < 10:
            return None
        med = float(np.median(v_oot))
        sig = float(1.4826 * np.median(np.abs(v_oot - med)))
        return round(float((np.median(v_in) - med) / max(sig, 1e-9)), 2)

    return {
        "s56_lc_key": lc_k,
        "in_transit_cadences_total": n_tot_in,
        "in_transit_quality_nonzero": n_q_nonzero_in,
        "momentum_dumps_within_2d": len(desat_times),
        "nearest_momentum_dump_d": round(nearest_desat_d, 4) if nearest_desat_d is not None else None,
        "straylight_flags_in_transit": int(((q[in_tr] & 2048) > 0).sum()),
        "sap_bkg_shift_sigma": _shift_sig(bkg),
        "pos_corr1_shift_sigma": _shift_sig(pc1),
        "pos_corr2_shift_sigma": _shift_sig(pc2),
        "mom_centr1_shift_sigma": _shift_sig(mc1),
        "mom_centr2_shift_sigma": _shift_sig(mc2),
    }


def order_d_all_17_aliases() -> list[dict[str, Any]]:
    """Complete alias accounting for ALL n = 1..17 (879.458 / n in [50, 1000] d)."""
    all_17 = [(S56_BTJD - ORIG_BTJD) / n for n in range(1, 18)]
    hist_secs = [14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 40, 41, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86]
    # Run check_historical_aliases in 3 batches (since it caps at 8 per call)
    res = []
    for start in range(0, 17, 6):
        batch = check_historical_aliases(TID, ORIG_BTJD, DUR_D, DEPTH_OBS, all_17[start : start + 6], hist_secs)
        for idx, item in enumerate(batch, start=start + 1):
            item["n"] = idx
            res.append(item)
    return res


def main() -> int:
    t0 = time.monotonic()
    lc24_k, _ = _find_spoc_keys(TID, 56)
    lc56 = _read_spoc_lc(lc24_k)
    ra, dec = lc56["ra"], lc56["dec"]

    print("=== ORDER A: S56 3 Flagged Comparison Stars ===", flush=True)
    res_a = order_a_inspect_s56_comparison_stars(ra, dec)
    for f in res_a["flagged_stars"]:
        print("  FLAGGED:", f, flush=True)

    print("=== ORDER B: S83 146.57667 d Prediction (BTJD 3572.37333) ===", flush=True)
    res_b = order_b_investigate_s83(ra, dec)
    print("  S83:", json.dumps(res_b, indent=2), flush=True)

    print("=== ORDER C: S56 Spacecraft Systematics ===", flush=True)
    res_c = order_c_s56_spacecraft_diagnostics()
    print("  S56_SYS:", json.dumps(res_c, indent=2), flush=True)

    print("=== ORDER D: All 17 Aliases (n=1..17) ===", flush=True)
    res_d = order_d_all_17_aliases()
    for a in res_d:
        print(f"  n={a['n']:2d} P={a['period_d']:7.3f}d: windows={a['n_covered_windows']:2d}, elim_95pct={a['eliminated_ge_95pct_inj']}", flush=True)

    out = {
        "schema": "coldworlds-toi2298-quarantine-v1",
        "authority": "CW-CR-018 (Q25)",
        "run_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "elapsed_s": round(time.monotonic() - t0, 2),
        "order_a_s56_comparison_stars": res_a,
        "order_b_s83_prediction": res_b,
        "order_c_s56_spacecraft": res_c,
        "order_d_all_17_aliases": res_d,
    }
    out_dir = Path("docs/reports/PHASE-3B")
    js = out_dir / "toi2298-quarantine.json"
    js.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"\nDONE in {out['elapsed_s']}s -> {js}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
