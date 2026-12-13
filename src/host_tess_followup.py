"""HOSTS-17 (part d): TESS per-event reference SNR and conditional follow-up probability for all 3,521 hosts.

Noise model (Sullivan et al. 2015, ApJ 809, 77 §6.3; Stassun et al. 2018, AJ 156, 102):
  F0          = 1.5e8 e-/s at Tmag = 0 (1.5e4 e-/s at Tmag = 10)
  N_star      = F0 * 10^(-0.4 * Tmag) * 3600 e- in 1 h
  N_pix(Tmag) = 16 (Tmag < 10), 9 (10 <= Tmag < 12.5), 4 (Tmag >= 12.5)
  B_sky       = 30 e-/s/pix (high ecliptic latitude Kepler field, beta ~ +65 deg)
  read_noise  = 10 e-/pix per 2 s exposure (1,800 exposures/h)
  sigma_sys   = 60 ppm in 1 h (systematic floor)
  sigma_1h    = sqrt((N_star + N_sky + N_read^2) / N_star^2 * 1e12 + sigma_sys^2)  [ppm]

Reference event (HOSTS-500-SELECTION v1 §3):
  depth_ppm   = 1000 ppm, duration = 12 h (REF_DURATION_D = 0.5 d), TESS_MIN_SNR = 7.0
  SNR_12h(T, c) = (1000 / (1 + c)) / (sigma_1h(T) / sqrt(12))

Dilution policy (exact physical bound, never imputes c = 0):
  - If Tmag is None or sector list is None -> tess_followup = None (unknown, neutral 0.5 in selection).
  - If sector list is empty -> tess_followup = 0.0 (verified no archived TESS coverage).
  - If TIC contratio c is present -> compute SNR_12h(T, c) and evaluate src.host_selection.tess_followup.
  - If TIC contratio is None: compute strict upper bound SNR_max = SNR_12h(T, c=0). Since c >= 0 can
    only lower SNR, SNR_max < 7.0 proves SNR < 7.0 for every physical c >= 0 -> tess_followup = 0.0
    ("faint_below_threshold"). If SNR_max >= 7.0 and contratio is None -> tess_followup = None
    ("unknown_bright_no_contratio", stays unknown per HOSTS-17, never treated as c = 0).

Usage:
  python -m src.host_tess_followup \
    docs/reports/HOSTS-META/run \
    docs/reports/HOSTS-META/tic-match.json \
    docs/reports/HOSTS-META/tess-sectors.json \
    docs/reports/HOSTS-META/tess-intervals.json \
    docs/reports/HOSTS-META/tess-followup.json
"""
import argparse
import hashlib
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from src.host_metadata import segments_to_times
from src.host_selection import TESS_MIN_SNR, kepler_window, tess_followup
from src.host_tess_intervals import host_intervals

SCHEMA = "coldworlds.host-tess-followup.v1"

# Published TESS 1-hour photometric noise model constants (Sullivan+2015 §6.3)
F0_E_PER_S = 1.5e8
EXPOSURE_1H_S = 3600.0
FRAMES_PER_HOUR = 1800.0
READ_NOISE_E = 10.0
SKY_BKG_E_PER_S_PIX = 30.0
SYS_FLOOR_1H_PPM = 60.0
REF_DEPTH_PPM = 1000.0
REF_DURATION_H = 12.0


def aperture_pixels(tmag):
    if tmag < 10.0:
        return 16.0
    if tmag < 12.5:
        return 9.0
    return 4.0


def sigma_1h_ppm(tmag):
    n_star = F0_E_PER_S * (10.0 ** (-0.4 * float(tmag))) * EXPOSURE_1H_S
    n_pix = aperture_pixels(float(tmag))
    n_sky = SKY_BKG_E_PER_S_PIX * EXPOSURE_1H_S * n_pix
    n_read2 = (READ_NOISE_E ** 2) * FRAMES_PER_HOUR * n_pix
    var_ppm2 = ((n_star + n_sky + n_read2) / (n_star ** 2)) * 1e12 + SYS_FLOOR_1H_PPM ** 2
    return math.sqrt(var_ppm2)


def ref_snr_12h(tmag, contratio):
    """Per-event SNR for a 1,000 ppm, 12 h transit at Tmag and contamination ratio c >= 0."""
    if tmag is None or contratio is None:
        return None
    if contratio < 0:
        raise ValueError(f"negative contratio: {contratio}")
    sig12 = sigma_1h_ppm(tmag) / math.sqrt(REF_DURATION_H)
    return (REF_DEPTH_PPM / (1.0 + float(contratio))) / sig12


def classify_snr(tmag, contratio):
    """Return (ref_snr_or_None, snr_upper_bound_or_None, dilution_status)."""
    if tmag is None:
        return None, None, "unknown_no_tmag"
    snr_max = ref_snr_12h(tmag, 0.0)
    if contratio is not None:
        return ref_snr_12h(tmag, contratio), snr_max, "tic_contratio"
    if snr_max < TESS_MIN_SNR:
        return None, snr_max, "faint_below_threshold"
    return None, snr_max, "unknown_bright_no_contratio"


def _compute_one(args):
    kic, meta_path, tmag, contratio, sector_rows, orbits = args
    snr, snr_max, status = classify_snr(tmag, contratio)
    sig1h = round(sigma_1h_ppm(tmag), 2) if tmag is not None else None
    snr_r = round(snr, 4) if snr is not None else None
    snr_max_r = round(snr_max, 4) if snr_max is not None else None

    if sector_rows is None or tmag is None:
        return {"kic": kic, "tmag": tmag, "contratio": contratio, "sigma_1h_ppm": sig1h,
                "ref_snr_12h": snr_r, "snr_upper_bound": snr_max_r, "dilution_status": status,
                "n_sectors": None, "tess_followup": None}
    if not sector_rows:
        return {"kic": kic, "tmag": tmag, "contratio": contratio, "sigma_1h_ppm": sig1h,
                "ref_snr_12h": snr_r, "snr_upper_bound": snr_max_r, "dilution_status": status,
                "n_sectors": 0, "tess_followup": 0.0}
    if status == "unknown_bright_no_contratio":
        return {"kic": kic, "tmag": tmag, "contratio": contratio, "sigma_1h_ppm": sig1h,
                "ref_snr_12h": None, "snr_upper_bound": snr_max_r, "dilution_status": status,
                "n_sectors": len(sector_rows), "tess_followup": None}
    if status == "faint_below_threshold" or (snr is not None and snr < TESS_MIN_SNR):
        return {"kic": kic, "tmag": tmag, "contratio": contratio, "sigma_1h_ppm": sig1h,
                "ref_snr_12h": snr_r, "snr_upper_bound": snr_max_r, "dilution_status": status,
                "n_sectors": len(sector_rows), "tess_followup": 0.0}

    # Bright enough to detect (snr >= TESS_MIN_SNR): evaluate conditional probability on Kepler window
    d = json.loads(Path(meta_path).read_text())
    _, _, K, periods, t0s = kepler_window(segments_to_times(d["segments"]))
    ivs = host_intervals(sector_rows, orbits)
    segs = [(x["start_bkjd"], x["end_bkjd"], snr) for x in ivs]
    tf = tess_followup(K, periods, t0s, segs)
    return {"kic": kic, "tmag": tmag, "contratio": contratio, "sigma_1h_ppm": sig1h,
            "ref_snr_12h": snr_r, "snr_upper_bound": snr_max_r, "dilution_status": status,
            "n_sectors": len(sector_rows), "tess_followup": tf}


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build(meta_run, tic_path, sectors_path, intervals_path, workers=4):
    tic_doc = json.loads(Path(tic_path).read_text())
    sec_doc = json.loads(Path(sectors_path).read_text())
    iv_doc = json.loads(Path(intervals_path).read_text())
    orbits = {int(s): [tuple(x) for x in ivs] for s, ivs in iv_doc["sectors"].items()}
    tic_hosts = tic_doc["hosts"]

    tasks = []
    for r in sec_doc["rows"]:
        kic = int(r["kic"])
        t = tic_hosts.get(str(kic), {})
        tasks.append((kic, str(Path(meta_run) / f"{kic}.json"),
                      t.get("tmag"), t.get("contratio"), r["sectors"], orbits))

    if workers > 1:
        with ProcessPoolExecutor(workers) as ex:
            rows = list(ex.map(_compute_one, tasks))
    else:
        rows = [_compute_one(t) for t in tasks]
    rows.sort(key=lambda r: r["kic"])

    by_status = {}
    for r in rows:
        by_status[r["dilution_status"]] = by_status.get(r["dilution_status"], 0) + 1
    non_null = [r["tess_followup"] for r in rows if r["tess_followup"] is not None]
    pos = [v for v in non_null if v > 0]
    body = {
        "schema": SCHEMA,
        "noise_model": {
            "reference": "Sullivan et al. (2015, ApJ 809, 77 §6.3); Stassun et al. (2018, AJ 156, 102)",
            "F0_e_per_s": F0_E_PER_S, "exposure_1h_s": EXPOSURE_1H_S,
            "frames_per_hour": FRAMES_PER_HOUR, "read_noise_e": READ_NOISE_E,
            "sky_bkg_e_per_s_pix": SKY_BKG_E_PER_S_PIX, "sys_floor_1h_ppm": SYS_FLOOR_1H_PPM,
            "aperture_pixels": {"T<10": 16, "10<=T<12.5": 9, "T>=12.5": 4},
            "ref_depth_ppm": REF_DEPTH_PPM, "ref_duration_h": REF_DURATION_H,
            "tess_min_snr": TESS_MIN_SNR,
        },
        "dilution_policy": (
            "Exact physical bound, never imputes c=0: stars with TIC contratio use SNR_12h(T, c); "
            "stars without TIC contratio whose strict upper bound SNR_12h(T, c=0) < 7.0 are verified "
            "non-detectable (tess_followup=0.0); bright stars without TIC contratio (SNR_max >= 7.0) "
            "stay unknown (tess_followup=None, neutral 0.5 in host_selection.py)."
        ),
        "inputs_sha256": {
            "tic_match": _sha(tic_path),
            "tess_sectors": _sha(sectors_path),
            "tess_intervals": _sha(intervals_path),
        },
        "counts": {
            "hosts": len(rows),
            "unknown": len(rows) - len(non_null),
            "zero": len(non_null) - len(pos),
            "positive": len(pos),
            "median_positive": round(sorted(pos)[len(pos) // 2], 6) if pos else None,
            "by_dilution_status": by_status,
        },
        "rows": rows,
    }
    body["rows_sha256"] = hashlib.sha256(
        json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return body


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for a in ("meta_run", "tic_match", "tess_sectors", "tess_intervals", "out"):
        ap.add_argument(a)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(argv)
    body = build(a.meta_run, a.tic_match, a.tess_sectors, a.tess_intervals, a.workers)
    Path(a.out).write_text(json.dumps(body, indent=1, sort_keys=True) + "\n")
    print(json.dumps({"counts": body["counts"], "rows_sha256": body["rows_sha256"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
