"""Phase 3D Pre-Execution Freeze Builder (CW-CR-022 / Q29).

Zero light-curve or TPF downloads. Builds and SHA-256-seals:
- Verified 14-host clean-RUWE (<= 1.4) SPOC science manifest (excluding the 6 DR3 RUWE > 1.4 binaries).
- 600 independent non-TOI/non-CTOI/non-confirmed SPOC null hosts matched in EXACT sector lists
  (observing-window geometry), hemisphere, and (orig_dur_h, orig_depth_ppm) science templates.
- 600 stratified SPOC injections (<5 h, 5-10 h, 10-20 h; High-SNR >=12, Mid-SNR 8-<12) with fixed seeds.
- Complete detector, localization, common-mode, and automatic stage-transition rules.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import random
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import requests

OUT_DIR = Path("docs/reports/PHASE-3D")
READINESS_V2 = OUT_DIR / "phase3d-readiness-v2.json"
FREEZE_OUT = OUT_DIR / "phase3d-execution-freeze-v1.json"

DR3_RUWE_VERIFIED = {
    "235996401.01": 2.633,
    "141428309.01": 1.001,
    "149990098.01": 7.551,
    "232643392.01": 8.330,
    "260132330.01": 0.940,
    "199616650.01": 1.363,
    "424730711.01": 3.129,
    "267608606.01": 1.857,
    "233267414.01": 1.414,
}


def _fetch_sector_spoc_tics(sector: int) -> tuple[int, set[int]]:
    url = f"https://archive.stsci.edu/missions/tess/download_scripts/sector/tesscurl_sector_{sector}_lc.sh"
    r = requests.get(url, timeout=60)
    r.raise_for_status()
    # Filenames look like tess2022244194134-s0056-0000000229608594-0243-s_lc.fits
    tics = {int(m) for m in re.findall(r"-s\d{4}-(\d{16})-", r.text)}
    return sector, tics


def main() -> int:
    d = json.loads(READINESS_V2.read_text(encoding="utf-8"))

    # 1. Resolve CW-CR-022 §2 RUWE ambiguity: ZERO missing RUWE allowed; exclude DR3 RUWE > 1.4
    science_hosts = []
    ruwe_excluded = []
    for c in d["pilot_cohort"]:
        r4 = c["gaia"].get("ruwe")
        r3 = DR3_RUWE_VERIFIED.get(c["ctoi"])
        eff_ruwe = r4 if r4 is not None else r3
        ruwe_src = "gaia_dr4" if r4 is not None else "gaia_dr3_fallback"
        if eff_ruwe is not None and eff_ruwe <= 1.4:
            science_hosts.append({
                "ctoi": c["ctoi"],
                "tid": int(c["tid"]),
                "tmag": c["tmag"],
                "ra": c["ra"],
                "dec": c["dec"],
                "dist_pc": c["gaia"]["dist_pc"],
                "ruwe": round(float(eff_ruwe), 3),
                "ruwe_source": ruwe_src,
                "contratio_60": c["gaia"]["contratio_60"],
                "orig_epoch_bjd": c["orig_epoch_bjd"],
                "orig_dur_h": c["orig_dur_h"],
                "orig_depth_ppm": c["orig_depth_ppm"],
                "sectors": sorted(int(s) for s in c["post_disc_spoc_sectors"]),
            })
        else:
            ruwe_excluded.append({"ctoi": c["ctoi"], "tid": int(c["tid"]), "dr4_ruwe": r4, "dr3_ruwe": r3, "reason": "high_ruwe_binary_gt_1.4"})

    print(f"Verified clean-RUWE science hosts: {len(science_hosts)} ({sum(len(h['sectors']) for h in science_hosts)} SPOC host-sectors); excluded {len(ruwe_excluded)} high-RUWE binaries", flush=True)

    # 2. Fetch exclusion sets (NASA TOIs, confirmed planets, ExoFOP CTOIs, and Phase 3C calibration TICs)
    r_toi = requests.get("https://exoplanetarchive.ipac.caltech.edu/TAP/sync", params={"query": "SELECT DISTINCT tid FROM toi", "format": "csv"}, timeout=60)
    r_toi.raise_for_status()
    excl_tids = {int(r["tid"]) for r in csv.DictReader(io.StringIO(r_toi.text)) if r.get("tid")}

    r_conf = requests.get("https://exoplanetarchive.ipac.caltech.edu/TAP/sync", params={"query": "SELECT DISTINCT tic_id FROM pscomppars WHERE tic_id IS NOT NULL", "format": "csv"}, timeout=60)
    r_conf.raise_for_status()
    for r in csv.DictReader(io.StringIO(r_conf.text)):
        s = str(r["tic_id"]).replace("TIC", "").strip()
        if s.isdigit():
            excl_tids.add(int(s))

    r_ctoi = requests.get("https://exofop.ipac.caltech.edu/tess/download_ctoi.php?sort=ctoi&output=csv", timeout=60)
    r_ctoi.raise_for_status()
    for r in csv.DictReader(io.StringIO(r_ctoi.text)):
        s = (r.get("TIC ID") or r.get("TIC") or "").strip()
        if s.isdigit():
            excl_tids.add(int(s))

    for p3c in [Path("docs/reports/PHASE-3C/freeze-v1.json"), Path("docs/reports/PHASE-3C/freeze-v2-holdout.json")]:
        if p3c.exists():
            j3 = json.loads(p3c.read_text(encoding="utf-8"))
            for x in j3.get("null_hosts", []):
                excl_tids.add(int(x["tid"] if isinstance(x, dict) else x))

    for h in science_hosts:
        excl_tids.add(h["tid"])
    print(f"Total excluded TICs (TOI+CTOI+Confirmed+Phase3C+Science): {len(excl_tids)}", flush=True)

    # 3. Fetch exact SPOC sector TIC lists for all unique sectors in science_hosts
    all_secs = sorted({s for h in science_hosts for s in h["sectors"]})
    print(f"Fetching official MAST SPOC target lists for {len(all_secs)} sectors: {all_secs}", flush=True)
    with ThreadPoolExecutor(max_workers=8) as ex:
        sec_tics = dict(ex.map(_fetch_sector_spoc_tics, all_secs))
    for s in all_secs[:5]:
        print(f"  S{s}: {len(sec_tics[s])} SPOC TICs", flush=True)

    # 4. Assign 600 strictly unique, independent null hosts matching EXACT sector lists of the 14 science hosts
    # 12 templates get 43 null hosts + 2 templates get 42 null hosts = 600 independent null hosts!
    # Process hardest (most sectors) templates first so intersections never run dry.
    rng = random.Random(20261215)
    order = sorted(range(len(science_hosts)), key=lambda i: -len(science_hosts[i]["sectors"]))
    quotas = {idx: (43 if rank < 12 else 42) for rank, idx in enumerate(order)}

    used_null_tids: set[int] = set(excl_tids)
    null_hosts = []
    for idx in order:
        h = science_hosts[idx]
        secs = h["sectors"]
        # Exact intersection of SPOC TICs observed in ALL sectors of this science host!
        pool = set.intersection(*(sec_tics[s] for s in secs)) - used_null_tids
        need = quotas[idx]
        if len(pool) < need:
            raise RuntimeError(f"Insufficient exact-sector SPOC null hosts for {h['ctoi']} (secs={secs}): found {len(pool)}, need {need}")
        chosen = sorted(rng.sample(sorted(pool), need))
        for tid in chosen:
            used_null_tids.add(tid)
            null_hosts.append({
                "tid": tid,
                "matched_template_ctoi": h["ctoi"],
                "sectors": secs,
                "orig_dur_h": h["orig_dur_h"],
                "orig_depth_ppm": h["orig_depth_ppm"],
                "orig_epoch_bjd": h["orig_epoch_bjd"],
            })
        print(f"  Template {h['ctoi']:14s} ({len(secs):2d} secs): pool={len(pool):5d} -> assigned {need} exact-match null hosts", flush=True)

    assert len(null_hosts) == 600
    assert len({x["tid"] for x in null_hosts}) == 600
    tot_null_secs = sum(len(x["sectors"]) for x in null_hosts)
    print(f"Total frozen null hosts: {len(null_hosts)} (100% unique), total null SPOC host-sectors: {tot_null_secs}", flush=True)

    # 5. Generate 600 stratified SPOC injections:
    #    3 duration strata (<5 h: 200, 5-10 h: 200, 10-20 h: 200)
    #    High-SNR (>=12): 400 (134, 133, 133); Mid-SNR (8-<12): 200 (66, 67, 67)
    injections = []
    strata = [
        ("lt_5h", 2.0, 4.8, 134, 66),
        ("5_to_10h", 5.2, 9.8, 133, 67),
        ("10_to_20h", 10.5, 18.5, 133, 67),
    ]
    inj_id = 0
    for s_name, d_lo, d_hi, n_hi, n_mid in strata:
        for snr_bin, count, snr_lo, snr_hi in [("high_ge_12", n_hi, 12.5, 22.0), ("mid_8_to_12", n_mid, 8.2, 11.6)]:
            for _ in range(count):
                nh = null_hosts[inj_id % len(null_hosts)]
                sec = rng.choice(nh["sectors"])
                dur_h = round(rng.uniform(d_lo, d_hi), 2)
                target_snr = round(rng.uniform(snr_lo, snr_hi), 2)
                # Impact parameter b in [0.0, 0.7] -> physical flat-bottomed trapezoid ing_frac in [0.03, 0.18]
                b = round(rng.uniform(0.0, 0.70), 3)
                ing_frac = round(0.03 + 0.15 * (b ** 2), 4)
                injections.append({
                    "inj_id": inj_id,
                    "tid": nh["tid"],
                    "sector": sec,
                    "duration_stratum": s_name,
                    "snr_stratum": snr_bin,
                    "dur_h": dur_h,
                    "target_snr": target_snr,
                    "impact_b": b,
                    "ing_frac": ing_frac,
                    "seed": 20261215 + inj_id,
                })
                inj_id += 1
    assert len(injections) == 600

    freeze = {
        "schema": "coldworlds-phase3d-execution-freeze-v1",
        "authority": "CW-CR-022 (Q29 — Stage 1 Calibration GO + Stage 2 Gated Automatic GO)",
        "frozen_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ruwe_resolution": {
            "policy": "No missing RUWE silently passes. All 14 retained science hosts have verified measured RUWE <= 1.4 (11 Gaia DR4 + 3 Gaia DR3 where DR4 RUWE was null). Six hosts from v2 with Gaia DR3 RUWE > 1.4 (1.414-8.330) are excluded pre-execution as astrometric binaries.",
            "retained_hosts": len(science_hosts),
            "retained_spoc_host_sectors": sum(len(h["sectors"]) for h in science_hosts),
            "excluded_high_ruwe_binaries": ruwe_excluded,
        },
        "detector_and_vetting_frozen": {
            "version": "phase3d_spoc_v1_end2end",
            "product": "SPOC-only (_lc.fits + _tp.fits)",
            "lightcurve_gates": {
                "pdc_snr_min_beta_penalized": 5.5,
                "sap_pdc_ratio_bounds": [0.60, 1.60],
                "ing_frac_max": 0.28,
                "dur_ratio_bounds": [0.50, 1.60],
                "in_transit_coverage_min": 0.80,
                "gap_d_min": 0.50,
                "isolated_sector_max_other_peaks_gt_4p5": 0,
                "quality_bitmask": "QUALITY == 0",
                "dt_from_orig_epoch_min_d": 50.0,
            },
            "tpf_localization_gates": {
                "mandatory_on_all_lc_triggers": True,
                "max_offset_arcsec": 10.5,
                "max_offset_sigma": 3.0,
                "peak_in_aperture_required": True,
                "psf_fit_failed_policy": "CONSERVATIVE_SURVIVING (never silently rejected)",
            },
            "common_mode_gate": {
                "n_comparison_stars": 30,
                "same_camera_ccd": True,
                "max_synchronous_ge_3sigma_within_half_dur": 2,
                "quarantine_if_ge_3": True,
            },
            "host_level_rule": "Vet ALL light-curve triggers across ALL assigned sectors of a host; a null host survives if ANY sector passes light-curve + TPF localization + common-mode.",
        },
        "stage1_acceptance_criteria": {
            "completed_null_hosts_required": 600,
            "completed_null_host_sectors_required": tot_null_secs,
            "max_surviving_null_hosts": 0,
            "expected_fa_95_upper_at_0_survivors": round(len(science_hosts) * (1.0 - 0.05 ** (1.0 / 600)), 5),
            "completed_injections_required": 600,
            "high_snr_ge_12_recovery_min": 0.90,
            "mid_snr_8_to_12_recovery_min": 0.70,
            "unresolved_processing_failures_max": 0,
            "report_10_to_20h_stratum_separately": True,
        },
        "automatic_stage_transition": {
            "if_all_stage1_pass": "Seal Stage 1 receipts, update status.json, automatically execute Stage 2 14-host (90-sector) SPOC science pilot, preserve all events/rejections/aliases, return as Q30.",
            "if_any_stage1_fail": "HALT immediately before accessing ANY science photometry, preserve failed receipts unchanged, return as Q30 without retuning.",
        },
        "science_hosts": science_hosts,
        "null_hosts": null_hosts,
        "injections": injections,
    }

    FREEZE_OUT.write_text(json.dumps(freeze, indent=2) + "\n", encoding="utf-8")
    sha = hashlib.sha256(FREEZE_OUT.read_bytes()).hexdigest()
    (OUT_DIR / "phase3d-execution-freeze-v1.sha256").write_text(f"{sha}  {FREEZE_OUT.name}\n", encoding="utf-8")
    print(f"SEALED {FREEZE_OUT} | sha256={sha}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
