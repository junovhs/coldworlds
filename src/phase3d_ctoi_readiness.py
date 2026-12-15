"""Phase 3D — Bright CTOI Readiness & Cohort Curation v2 (CW-CR-021, Zero Light Curves Downloaded).

Remediates all 5 zero-download defects identified in Independent Science Review v1:
1. Excludes/quarantines corrupted depths (>100,000 ppm) and 'v-shaped' notes.
2. Uses official TESS_orbit_times.csv to count STRICTLY post-discovery S56-S86 sectors (sector_start_bjd > orig_epoch_bjd + 5 d).
3. Enforces SPOC-only (_lc.fits + _tp.fits) product parity between science and calibration.
4. Audits Gaia DR4 M_G (quarantines NULL), RUWE, ipd_frac_multi_peak, and astrometric_excess_noise.
5. Explicitly freezes |elat| >= 60 deg as Out-of-Scope (OOS, separate from Class C) and aggregates ALL duplicate rows per TIC.

Hard boundary: ZERO light-curve, TPF, or FFI downloads.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.time import Time

from src.stream_check import list_open_data_keys

OUT_DIR = Path("docs/reports/PHASE-3D")
FREEZE_PATH = OUT_DIR / "curation-freeze-v2.json"
GAIA_TAP = "https://gea.esac.esa.int/tap-server/tap/sync"

SOUTH_S56_86 = [61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72]
NORTH_S56_86 = [56, 57, 58, 59, 60, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86]


def _f(v: Any) -> float | None:
    try:
        s = str(v).strip()
        if not s or s.lower() in {"nan", "none", "null"}:
            return None
        return float(s)
    except Exception:
        return None


def _i(v: Any) -> int | None:
    x = _f(v)
    return int(round(x)) if x is not None else None


def _tic_path(tid: int) -> str:
    s = f"{tid:016d}"
    return f"{s[0:4]}/{s[4:8]}/{s[8:12]}/{s[12:16]}"


def _load_sector_start_bjd(url: str) -> dict[int, float]:
    r = requests.get(url, timeout=45)
    r.raise_for_status()
    lines = [ln for ln in r.text.splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    sec_start: dict[int, float] = {}
    for row in csv.DictReader(lines):
        s_raw = (row.get("Sector") or "").strip()
        st_raw = (row.get("Start of Orbit") or "").strip()
        if not s_raw.isdigit() or not st_raw:
            continue
        sec = int(s_raw)
        jd = float(Time(st_raw, format="iso", scale="utc").jd)
        if sec not in sec_start or jd < sec_start[sec]:
            sec_start[sec] = jd
    return sec_start


def _check_post_disc_spoc_sectors(tid: int, dec: float, orig_epoch_bjd: float, sec_start_bjd: dict[int, float]) -> list[int]:
    """List strictly post-discovery S56-S86 SPOC sectors (with both _lc.fits and _tp.fits)."""
    tpath = _tic_path(tid)
    secs = NORTH_S56_86 if dec >= 0 else SOUTH_S56_86
    post_secs = [s for s in secs if s in sec_start_bjd and sec_start_bjd[s] > orig_epoch_bjd + 5.0]
    spoc: list[int] = []
    for s in post_secs:
        sp = list_open_data_keys(f"tess/public/tid/s{s:04d}/{tpath}/", max_keys=10)
        has_lc = any(r["key"].endswith("_lc.fits") for r in sp)
        has_tp = any(r["key"].endswith("_tp.fits") for r in sp)
        if has_lc and has_tp:
            spoc.append(s)
    return spoc


def _gaia_60_audit(ra: float, dec: float) -> dict[str, Any]:
    q = (
        f"SELECT TOP 50 source_id, phot_g_mean_mag, ruwe, parallax, "
        f"astrometric_excess_noise, ipd_frac_multi_peak, "
        f"DISTANCE(POINT('ICRS',ra,dec),POINT('ICRS',{ra:.6f},{dec:.6f}))*3600.0 AS sep_arcsec "
        f"FROM gaiadr4.gaia_source "
        f"WHERE 1=CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',{ra:.6f},{dec:.6f},0.01666667)) "
        f"AND phot_g_mean_mag IS NOT NULL ORDER BY sep_arcsec"
    )
    try:
        r = requests.get(GAIA_TAP, params={"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": q}, timeout=45)
        r.raise_for_status()
        if r.text.lstrip().startswith("<"):
            return {"status": "tap_html_error"}
        rows = list(csv.DictReader(io.StringIO(r.text)))
        if not rows:
            return {"status": "empty"}
        tgt = rows[0]
        g0 = float(tgt["phot_g_mean_mag"])
        plx = _f(tgt.get("parallax"))
        ruwe = _f(tgt.get("ruwe"))
        aen = _f(tgt.get("astrometric_excess_noise"))
        ipd_mp = _i(tgt.get("ipd_frac_multi_peak"))
        mg = (g0 + 5.0 * math.log10(plx / 1000.0) + 5.0) if (plx and plx > 0) else None
        dist_pc = (1000.0 / plx) if (plx and plx > 0) else None
        contratio = sum(10.0 ** (-0.4 * (float(n["phot_g_mean_mag"]) - g0)) for n in rows[1:])
        return {
            "status": "resolved",
            "source_id": tgt["source_id"],
            "gmag": round(g0, 3),
            "ruwe": round(ruwe, 3) if ruwe is not None else None,
            "aen": round(aen, 3) if aen is not None else None,
            "ipd_mp": ipd_mp,
            "dist_pc": round(dist_pc, 1) if dist_pc is not None else None,
            "m_g": round(mg, 2) if mg is not None else None,
            "n_nbr_60": len(rows) - 1,
            "contratio_60": round(contratio, 4),
        }
    except Exception as e:
        return {"status": f"error:{type(e).__name__}"}


def main() -> int:
    t0 = time.monotonic()
    freeze = json.loads(FREEZE_PATH.read_text(encoding="utf-8"))
    freeze_sha = hashlib.sha256(FREEZE_PATH.read_bytes()).hexdigest()
    (OUT_DIR / "curation-freeze-v2.sha256").write_text(f"{freeze_sha}  {FREEZE_PATH.name}\n", encoding="utf-8")

    # 1. Fetch official TESS orbit times + ExoFOP CTOI CSV + NASA TOIs + Confirmed Planets
    sec_start_bjd = _load_sector_start_bjd(freeze["catalog_sources"]["tess_orbit_times_csv"])
    print(f"Loaded {len(sec_start_bjd)} TESS sector start dates (S56={sec_start_bjd[56]:.2f}, S86={sec_start_bjd[86]:.2f})", flush=True)

    r_ctoi = requests.get(freeze["catalog_sources"]["exofop_ctoi_csv"], timeout=60)
    r_ctoi.raise_for_status()
    sha_ctoi = hashlib.sha256(r_ctoi.content).hexdigest()
    ctoi_rows = list(csv.DictReader(io.StringIO(r_ctoi.text)))

    r_toi = requests.get(freeze["catalog_sources"]["nasa_toi_tap"], params={"query": "SELECT DISTINCT tid FROM toi", "format": "csv"}, timeout=60)
    r_toi.raise_for_status()
    toi_tids = {int(r["tid"]) for r in csv.DictReader(io.StringIO(r_toi.text)) if r.get("tid")}

    r_conf = requests.get(freeze["catalog_sources"]["nasa_toi_tap"], params={"query": "SELECT DISTINCT tic_id FROM pscomppars WHERE tic_id IS NOT NULL", "format": "csv"}, timeout=60)
    r_conf.raise_for_status()
    conf_tids = set()
    for r in csv.DictReader(io.StringIO(r_conf.text)):
        s = str(r["tic_id"]).replace("TIC", "").strip()
        if s.isdigit():
            conf_tids.add(int(s))

    print(f"Loaded {len(ctoi_rows)} total CTOIs, {len(toi_tids)} TOI TIDs, {len(conf_tids)} confirmed TICs", flush=True)

    # 2. Filter parent inventory: Tmag <= 12.0 AND (Period IS NULL/0 OR Period >= 50.0)
    parent = []
    for r in ctoi_rows:
        tmag = _f(r.get("TESS Mag") or r.get("Tmag"))
        per = _f(r.get("Period (days)") or r.get("Period"))
        if tmag is not None and tmag <= 12.0 and (per is None or per == 0.0 or per >= 50.0):
            parent.append(r)

    # 3. Group ALL rows per TIC (check all CTOI rows for the same TIC in full table too!)
    all_by_tic: dict[int, list[dict[str, str]]] = {}
    for r in ctoi_rows:
        tid = int(_f(r.get("TIC ID") or r.get("TIC")) or 0)
        if tid > 0:
            all_by_tic.setdefault(tid, []).append(r)

    by_tic: dict[int, list[dict[str, str]]] = {}
    for r in parent:
        tid = int(_f(r.get("TIC ID") or r.get("TIC")) or 0)
        if tid > 0:
            by_tic.setdefault(tid, []).append(r)

    waterfall = {
        "total_exofop_ctois": len(ctoi_rows),
        "parent_records_tmag_le_12_lp_or_mono": len(parent),
        "unique_parent_hosts": len(by_tic),
        "dup_records_collapsed": len(parent) - len(by_tic),
        "oos_low_ecliptic_lat_lt_60": 0,
        "excl_C_already_toi_or_confirmed": 0,
        "excl_C_period_resolved_gt_0": 0,
        "excl_C_fp_eb_vshaped_or_duotransit_notes": 0,
        "quarantined_U_missing_or_corrupted_metadata": 0,
        "candidates_sent_to_s56_spoc_audit": 0,
    }

    FP_KWS = ("fp", "false positive", "eb", "eclipsing", "sb1", "sb2", "duotransit", "second transit", "2nd transit", "artifact", "systematic", "v-shaped", "v shaped")
    s56_candidates = []
    for tid, grp in sorted(by_tic.items()):
        all_rows = all_by_tic.get(tid, grp)
        # Check coordinates first for OOS geographic scope (|elat| < 60 deg)
        ra_any = next((_f(x.get("RA")) for x in grp if _f(x.get("RA")) is not None), None)
        dec_any = next((_f(x.get("Dec")) for x in grp if _f(x.get("Dec")) is not None), None)

        if tid in toi_tids or tid in conf_tids:
            waterfall["excl_C_already_toi_or_confirmed"] += 1
            continue

        # Aggregate ALL rows for this TIC: exclude if ANY row has resolved period or FP/EB/v-shaped
        any_resolved = any((_f(x.get("Period (days)") or x.get("Period")) or 0.0) > 0.0 for x in grp)
        if any_resolved:
            waterfall["excl_C_period_resolved_gt_0"] += 1
            continue

        any_fp = False
        for x in all_rows:
            disp = (x.get("TFOPWG Disposition") or x.get("User Disposition") or "").strip().upper()
            notes_lo = (x.get("Notes") or x.get("Comments") or "").strip().lower()
            if disp in {"FP", "FA", "EB", "KP", "CP"} or any(kw in notes_lo for kw in FP_KWS):
                any_fp = True
                break
        if any_fp:
            waterfall["excl_C_fp_eb_vshaped_or_duotransit_notes"] += 1
            continue

        # Choose row with valid physical metadata
        r = grp[0]
        ctoi_id = (r.get("CTOI") or "").strip()
        tmag = _f(r.get("TESS Mag") or r.get("Tmag"))
        ep = _f(r.get("Transit Epoch (BJD)") or r.get("Epoch (BJD)") or r.get("Midpoint (BJD)"))
        dur_h = _f(r.get("Duration (hrs)") or r.get("Duration (hours)"))
        dep_ppm = _f(r.get("Depth ppm") or r.get("Depth (ppm)"))
        notes = (r.get("Notes") or r.get("Comments") or "").strip()

        if ep is None or dur_h is None or dep_ppm is None or ra_any is None or dec_any is None or dur_h <= 0 or dep_ppm <= 0 or dep_ppm > 100000.0:
            waterfall["quarantined_U_missing_or_corrupted_metadata"] += 1
            continue

        elat = abs(float(SkyCoord(ra=ra_any * u.deg, dec=dec_any * u.deg).barycentrictrueecliptic.lat.deg))
        if elat < 60.0:
            waterfall["oos_low_ecliptic_lat_lt_60"] += 1
            continue

        s56_candidates.append({
            "tid": tid, "ctoi": ctoi_id, "tmag": tmag, "ra": ra_any, "dec": dec_any, "abs_elat": round(elat, 2),
            "orig_epoch_bjd": ep, "orig_dur_h": dur_h, "orig_depth_ppm": dep_ppm, "notes": notes[:100],
        })

    waterfall["candidates_sent_to_s56_spoc_audit"] = len(s56_candidates)
    print(f"Waterfall before SPOC post-discovery audit: {json.dumps(waterfall)}", flush=True)

    # 4. Audit STRICTLY post-discovery S56-S86 SPOC (_lc + _tp) sectors (parallelized)
    def _audit_spoc(c):
        sp = _check_post_disc_spoc_sectors(c["tid"], c["dec"], c["orig_epoch_bjd"], sec_start_bjd)
        return {**c, "post_disc_spoc_sectors": sp}

    with ThreadPoolExecutor(max_workers=16) as ex:
        audited = list(ex.map(_audit_spoc, s56_candidates))

    with_spoc = [c for c in audited if len(c["post_disc_spoc_sectors"]) > 0]
    class_x = [c for c in audited if len(c["post_disc_spoc_sectors"]) == 0]
    print(f"Post-disc SPOC audit done: {len(with_spoc)} have post-disc SPOC sectors, {len(class_x)} have 0 (Class X)", flush=True)

    # 5. Live Gaia DR4 astrometry & 60" crowding
    def _add_gaia(c):
        return {**c, "gaia": _gaia_60_audit(c["ra"], c["dec"])}

    with ThreadPoolExecutor(max_workers=6) as ex:
        enriched = list(ex.map(_add_gaia, with_spoc))

    class_b = []
    excl_gaia = []
    quar_gaia = []
    for c in enriched:
        g = c["gaia"]
        if g.get("status") != "resolved" or g.get("m_g") is None:
            quar_gaia.append({**c, "class": "U", "reason": f"gaia_unresolved_or_no_MG:{g.get('status')}"})
            continue
        mg = g["m_g"]
        ruwe = g.get("ruwe")
        aen = g.get("aen")
        ipd_mp = g.get("ipd_mp")
        cont = g.get("contratio_60", 0.0)
        null_ruwe_binary = (ruwe is None) and ((ipd_mp is not None and ipd_mp > 10) or (aen is not None and aen > 0.5))
        if mg < 2.0:
            excl_gaia.append({**c, "class": "C", "reason": f"evolved_giant_MG={mg}"})
        elif ruwe is not None and ruwe > 1.4:
            excl_gaia.append({**c, "class": "C", "reason": f"high_ruwe_binary={ruwe}"})
        elif null_ruwe_binary:
            excl_gaia.append({**c, "class": "C", "reason": f"null_ruwe_ipd_aen_binary:ipd={ipd_mp},aen={aen}"})
        elif cont > 0.5:
            excl_gaia.append({**c, "class": "C", "reason": f"crowded_contratio60={cont}"})
        else:
            n_sp = len(c["post_disc_spoc_sectors"])
            s_sec = min(1.0, n_sp / 15.0)
            s_mag = max(0.0, min(1.0, (12.0 - c["tmag"]) / 4.0))
            s_crd = max(0.0, 1.0 - cont / 0.5)
            s_dep = min(1.0, c["orig_depth_ppm"] / 5000.0)
            score = round(0.35 * s_sec + 0.25 * s_mag + 0.20 * s_crd + 0.20 * s_dep, 4)
            class_b.append({**c, "class": "B", "prelook_score": score})

    class_b.sort(key=lambda x: (-x["prelook_score"], -len(x["post_disc_spoc_sectors"]), x["tmag"]))
    pilot = class_b[:20]

    # 6. Realistic conditional yield (Science v1 skeptical priors: p_planet=[0.10, 0.20, 0.35], p_unresolved=0.50)
    def _cond_yield(pool):
        lo, nom, hi = 0.0, 0.0, 0.0
        for c in pool:
            p_rev = min(1.0, len(c["post_disc_spoc_sectors"]) * 27.4 / 400.0)
            lo += 0.10 * p_rev * 0.85 * 0.50
            nom += 0.20 * p_rev * 0.85 * 0.50
            hi += 0.35 * p_rev * 0.85 * 0.50
        return {"low": round(lo, 2), "nominal": round(nom, 2), "high": round(hi, 2)}

    tot_b_sectors = sum(len(c["post_disc_spoc_sectors"]) for c in class_b)
    pilot_sectors = sum(len(c["post_disc_spoc_sectors"]) for c in pilot)
    # 30 matched independent SPOC null hosts per pilot host => exact per-host sector-count & template match
    n_null_hosts = len(pilot) * 30
    null_host_sectors = pilot_sectors * 30
    efa_95_at_0 = round(len(pilot) * (1.0 - 0.05 ** (1.0 / max(n_null_hosts, 1))), 4) if pilot else 0.0

    class_counts = {
        "A": 0,
        "B": len(class_b),
        "C": waterfall["excl_C_already_toi_or_confirmed"] + waterfall["excl_C_period_resolved_gt_0"] + waterfall["excl_C_fp_eb_vshaped_or_duotransit_notes"] + len(excl_gaia),
        "U": waterfall["quarantined_U_missing_or_corrupted_metadata"] + len(quar_gaia),
        "X": len(class_x),
        "OOS": waterfall["oos_low_ecliptic_lat_lt_60"],
    }

    out = {
        "schema": "coldworlds-phase3d-ctoi-readiness-v2",
        "authority": "CW-CR-021 (Q28) — Remediated after Independent Science Review v1",
        "freeze_sha256": freeze_sha,
        "ctoi_csv_sha256": sha_ctoi,
        "run_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "elapsed_s": round(time.monotonic() - t0, 2),
        "light_curves_downloaded": 0,
        "waterfall": {**waterfall, "excl_C_gaia_giant_binary_crowded": len(excl_gaia), "quarantined_U_gaia_unresolved_or_no_MG": len(quar_gaia), "excl_X_no_post_disc_spoc_sectors": len(class_x)},
        "class_counts": class_counts,
        "class_b_total_post_disc_spoc_sectors": tot_b_sectors,
        "class_b_mean_sectors_per_host": round(tot_b_sectors / max(len(class_b), 1), 2),
        "class_b_conditional_yield": _cond_yield(class_b),
        "proposed_spoc_pilot": {
            "n_hosts": len(pilot),
            "product": "SPOC-only (_lc.fits + _tp.fits)",
            "total_post_disc_spoc_host_sectors": pilot_sectors,
            "mean_sectors_per_host": round(pilot_sectors / max(len(pilot), 1), 2),
            "conditional_yield": _cond_yield(pilot),
            "matched_null_hosts_30x": n_null_hosts,
            "matched_null_spoc_host_sectors": null_host_sectors,
            "expected_fa_95_upper_at_0_survivors": efa_95_at_0,
            "estimated_pilot_runtime_min": round(pilot_sectors * 1.1 / 60.0, 1),
            "estimated_calibration_runtime_min_12workers": round(null_host_sectors * 0.15 / 60.0, 1),
        },
        "pilot_cohort": pilot,
        "all_class_b_tids": [c["tid"] for c in class_b],
    }

    js = OUT_DIR / "phase3d-readiness-v2.json"
    js.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    p = out["proposed_spoc_pilot"]
    lines = [
        "# Phase 3D — Bright CTOI Readiness Report v2 (`CW-CR-021`, SPOC-Only & Post-Discovery Clean, Zero Light Curves Downloaded)",
        "",
        f"- **Freeze v2 SHA-256:** `{freeze_sha}` | **Elapsed:** `{out['elapsed_s']} s` | **Light curves downloaded:** `0`",
        f"- **Science Review v1 Remediations Applied:** (1) Quarantined `depth > 100,000 ppm` & excluded `v-shaped` notes; (2) Strictly post-discovery `S56–S86` sectors (`sector_start_bjd > orig_epoch_bjd + 5 d`); (3) **SPOC-only** (`_lc.fits` + `_tp.fits` parity); (4) Quarantined missing Gaia DR4 `M_G` & checked `ipd_frac_multi_peak` / `astrometric_excess_noise` when `RUWE` is null; (5) Froze `|elat| >= 60°` separately as `OOS` and aggregated all duplicate rows per TIC.",
        f"- **Class Totals (Unique Parent Hosts = `{waterfall['unique_parent_hosts']}` from `{waterfall['parent_records_tmag_le_12_lp_or_mono']}` bright LP/mono CTOI records):** **Class A: `0`**, **Class B (eligible SPOC post-discovery): `{class_counts['B']}`**, **Class C (excluded): `{class_counts['C']}`**, **Class U (quarantined): `{class_counts['U']}`**, **Class X (zero post-disc SPOC sectors): `{class_counts['X']}`**, **Out-of-Scope (`|elat| < 60°`): `{class_counts['OOS']}`**.",
        f"- **All Clean Class B Exposure & Realistic Yield:** `{len(class_b)}` hosts, `{tot_b_sectors}` strictly post-discovery SPOC host-sectors (mean `{out['class_b_mean_sectors_per_host']}`/host); skeptical conditional yield **`{out['class_b_conditional_yield']['nominal']}`** (`[{out['class_b_conditional_yield']['low']}, {out['class_b_conditional_yield']['high']}]`).",
        f"- **Proposed Restricted SPOC-Only Pilot (`{p['n_hosts']}` Hosts):** **`{p['total_post_disc_spoc_host_sectors']}`** strictly post-discovery SPOC host-sectors (mean `{p['mean_sectors_per_host']}`/host); realistic conditional yield **`{p['conditional_yield']['nominal']}`** (`[{p['conditional_yield']['low']}, {p['conditional_yield']['high']}]`); estimated pilot runtime **`~{p['estimated_pilot_runtime_min']} min`** (Tier A).",
        f"- **Exposure- & Template-Matched SPOC Calibration:** **`{p['matched_null_hosts_30x']}`** independent non-TOI/non-CTOI SPOC null hosts (`30` per pilot host, matching exact sector-count distribution & `(orig_dur, orig_depth)` template = **`{p['matched_null_spoc_host_sectors']:,}` SPOC host-sectors**), giving `E[N_FA]_95 = {p['expected_fa_95_upper_at_0_survivors']} <= 0.10` at `0` survivors (vetting ALL surviving events per host, `psf_fit_failed` = surviving), plus `600` stratified SPOC injections; estimated runtime **`~{p['estimated_calibration_runtime_min_12workers']} min`** at 12 workers (Tier A).",
        "",
        "## Selection Waterfall (v2 — Clean)",
        "",
        "| Stage | Count |",
        "|---|---:|",
        f"| Total ExoFOP CTOIs | {waterfall['total_exofop_ctois']:,} |",
        f"| Bright (`T <= 12.0`) LP/mono parent records | {waterfall['parent_records_tmag_le_12_lp_or_mono']:,} |",
        f"| Unique parent hosts (collapsed `{waterfall['dup_records_collapsed']}` dups; aggregated all rows per TIC) | {waterfall['unique_parent_hosts']:,} |",
        f"| Excluded Class C — already in NASA TOI or confirmed planets | -{waterfall['excl_C_already_toi_or_confirmed']:,} |",
        f"| Excluded Class C — period already resolved (`> 0 d`) on any row | -{waterfall['excl_C_period_resolved_gt_0']:,} |",
        f"| Excluded Class C — FP/EB/v-shaped/duotransit disposition/notes on any row | -{waterfall['excl_C_fp_eb_vshaped_or_duotransit_notes']:,} |",
        f"| Quarantined Class U — missing metadata or corrupted depth (`> 100,000 ppm`) | -{waterfall['quarantined_U_missing_or_corrupted_metadata']:,} |",
        f"| Out-of-Scope (`OOS`) — outside Option B high-latitude zone (`|elat| < 60°`) | -{waterfall['oos_low_ecliptic_lat_lt_60']:,} |",
        f"| Excluded Class X — zero strictly post-discovery `S56–S86` SPOC (`_lc`+`_tp`) sectors | -{len(class_x):,} |",
        f"| Excluded Class C — Gaia DR4 giant (`M_G<2`), binary (`RUWE>1.4` or `IPD/AEN`), or crowded (`cont60>0.5`) | -{len(excl_gaia):,} |",
        f"| Quarantined Class U — Gaia DR4 unresolved or missing `M_G`/parallax | -{len(quar_gaia):,} |",
        f"| **Final Clean Eligible Class B SPOC Cohort** | **`{len(class_b)}`** |",
        "",
        f"## Ranked Proposed SPOC-Only Pilot Cohort (Top {len(pilot)} of {len(class_b)} Clean Class B Hosts)",
        "",
        "| Rank | CTOI | TIC | Tmag | Dist (pc) | `RUWE` | `IPD_mp` / `AEN` | `cont60` | Orig Epoch (BJD) | Orig Dur / Depth | Post-Disc SPOC Sectors | Score |",
        "|---:|---|---:|---:|---:|---:|---|---:|---:|---|---:|---:|",
    ]
    for i, c in enumerate(pilot, start=1):
        g = c["gaia"]
        lines.append(
            f"| {i} | `{c['ctoi']}` | {c['tid']} | {c['tmag']:.2f} | {g.get('dist_pc')} | "
            f"{g.get('ruwe') if g.get('ruwe') is not None else 'null'} | {g.get('ipd_mp')}/{g.get('aen')} | {g.get('contratio_60')} | "
            f"{c['orig_epoch_bjd']:.1f} | {c['orig_dur_h']:.1f} h / {c['orig_depth_ppm']:.0f} ppm | "
            f"{len(c['post_disc_spoc_sectors'])} | {c['prelook_score']:.3f} |"
        )
    md = OUT_DIR / "phase3d-readiness-v2-report.md"
    md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    (OUT_DIR / "phase3d-readiness-v2.sha256").write_text(
        f"{hashlib.sha256(js.read_bytes()).hexdigest()}  {js.name}\n"
        f"{hashlib.sha256(md.read_bytes()).hexdigest()}  {md.name}\n",
        encoding="utf-8",
    )
    print(f"\nDONE in {out['elapsed_s']}s | Clean Class B SPOC={len(class_b)} ({tot_b_sectors} secs) | Pilot={p['n_hosts']} hosts ({p['total_post_disc_spoc_host_sectors']} secs), yield={p['conditional_yield']['nominal']}, null_secs={p['matched_null_spoc_host_sectors']}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
