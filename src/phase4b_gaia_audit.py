"""Phase 4B — Archival-Only Gaia DR4 Lane B (sig >= 10) & Lane A Novelty Audit (CW-CR-024).

STRICT BOUNDARIES (CW-CR-024 & OWNER-DIRECTIVE-2026-12-15):
- ZERO science photometry or FITS light-curve downloads.
- Pre-look SHA-256 freeze manifest written before inspecting per-star archival overlap.
- Workstream 4B-1: Lane B Tier-1 (G <= 12, d <= 200 pc, P = 50-1,000 d, m2 <= 25 M_J,
  significance >= 10, non-alias, non-NEA, non-multiple) MC conjunction windows W_95,
  tess-point archival sector footprint, and binary/contamination diagnostics —
  stratified by P < 400 d vs P >= 400 d and AstroSpectroSB1 vs Orbital.
- Workstream 4B-2: Lane A known NEA planet hosts x Gaia DR4 (m2 <= 25 M_J or P = 50-1,000 d)
  novelty audit against NEA pscomppars to separate already-known planets from genuinely
  unreported outer companions.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import requests

OUT_DIR = Path("docs/reports/PHASE-4B")
GAIA_TAP = "https://gea.esac.esa.int/tap-server/tap/sync"
NEA_TAP = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"

MJUP_PER_MSUN = 1047.5655
M2_MAX_MSUN = 25.0 / MJUP_PER_MSUN  # 0.023865 Msun (25 M_J)
GAIA_DR4_TREF_JD = 2457936.875      # J2017.5 (mid-DR4 astrometric reference epoch)
TESS_MID_EPOCH_JD = 2459500.0       # Representative archival TESS epoch (~2021-10)
ARCHIVAL_TESS_MAX_SECTOR = 96       # Latest public TESS FFI sector per MAST TESSCut (south CVZ), measured 2026-12-18
TESS_SECTOR_DAYS = 27.4

ALIAS_BANDS = ((175.0, 190.0), (345.0, 385.0))
SOLUTION_PRIORITY = {
    "AstroSpectroSB1": 0,
    "Orbital": 1,
    "OrbitalAlternative": 2,
    "OrbitalPoorlyConstrained": 3,
    "SB1": 4,
}

LANE_B_TIER1_SQL = (
    "SELECT m.source_id, m.m1, m.m1_lower, m.m1_upper, m.m2, m.m2_lower, m.m2_upper, "
    "m.fluxratio, m.fluxratio_upper, m.exoplanet_candidate_hrd_proba, "
    "m.lowmass_candidate_hrd_proba, m.combination_method, m.flag AS mass_flag, "
    "o.solution_type, o.subtype, o.period, o.period_error, "
    "o.eccentricity, o.eccentricity_error, o.t_periastron, o.t_periastron_error, "
    "o.inclination, o.inclination_error, o.arg_periastron, o.arg_periastron_error, "
    "o.pos_ascending_node, o.semi_major_axis, o.semi_major_axis_error, "
    "o.a_thiele_innes, o.a_thiele_innes_error, o.b_thiele_innes, o.b_thiele_innes_error, "
    "o.f_thiele_innes, o.f_thiele_innes_error, o.g_thiele_innes, o.g_thiele_innes_error, "
    "o.semi_amplitude_primary, o.semi_amplitude_primary_error, o.rv_n_good_obs_primary, "
    "o.significance, o.gof, o.tuwe, o.astrometric_jitter, o.flags AS orbit_flags, "
    "g.ra, g.dec, g.parallax, g.parallax_error, g.phot_g_mean_mag, g.bp_rp, "
    "g.ruwe, g.ipd_frac_multi_peak "
    "FROM gaiadr4.nss_masses m "
    "JOIN gaiadr4.nss_two_body_orbit o ON m.source_id = o.source_id "
    "JOIN gaiadr4.gaia_source g ON m.source_id = g.source_id "
    "WHERE m.m2 IS NOT NULL AND m.m2 <= 0.02387 "
    "AND o.period BETWEEN 50 AND 1000 "
    "AND o.significance >= 10 "
    "AND g.phot_g_mean_mag <= 12.0 "
    "AND g.parallax >= 5.0"
)


def _opt_float(val: Any) -> float | None:
    if val is None or val == "":
        return None
    try:
        f = float(val)
        return None if math.isnan(f) else f
    except (TypeError, ValueError):
        return None


def _opt_int(val: Any) -> int | None:
    if val is None or val == "":
        return None
    # Parse integers exactly: int(float(x)) rounds 19-digit Gaia source_ids to a
    # different ID and silently broke every ID-set lookup (GAIA-03).
    try:
        return int(str(val).strip())
    except (TypeError, ValueError):
        pass
    try:
        return int(float(val))
    except (TypeError, ValueError):
        return None


def is_in_alias_band(period: float) -> bool:
    return any(lo <= period <= hi for lo, hi in ALIAS_BANDS)


def _gaia_query(adql: str, retries: int = 3, timeout: int = 120) -> list[dict[str, str]]:
    last_err = None
    for a in range(retries):
        try:
            r = requests.post(
                GAIA_TAP,
                data={"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": adql},
                timeout=timeout,
            )
            if r.status_code == 503:
                time.sleep(1.5 * (a + 1))
                continue
            r.raise_for_status()
            if r.text.lstrip().startswith("<"):
                raise RuntimeError(f"TAP XML error: {r.text[:250]}")
            return list(csv.DictReader(io.StringIO(r.text)))
        except Exception as e:
            last_err = e
            time.sleep(1.0 * (a + 1))
    raise RuntimeError(f"Gaia TAP failed: {last_err}\nSQL: {adql}")


def _nea_query(sql: str, retries: int = 5, timeout: int = 90) -> list[dict[str, str]]:
    last_err = None
    for a in range(retries):
        try:
            r = requests.get(NEA_TAP, params={"query": sql, "format": "csv"}, timeout=timeout)
            if r.status_code in (429, 502, 503, 504):
                time.sleep(2.0 * (a + 1))
                continue
            r.raise_for_status()
            return list(csv.DictReader(io.StringIO(r.text)))
        except Exception as e:
            last_err = e
            time.sleep(2.0 * (a + 1))
    raise RuntimeError(f"NEA TAP failed after {retries} attempts: {last_err}")


def _fetch_id_set(table: str, source_ids: list[int], chunk_size: int = 400) -> set[int]:
    if not source_ids:
        return set()
    found: set[int] = set()
    for i in range(0, len(source_ids), chunk_size):
        chunk = ",".join(str(x) for x in source_ids[i : i + chunk_size])
        rows = _gaia_query(f"SELECT DISTINCT source_id FROM {table} WHERE source_id IN ({chunk})")
        for row in rows:
            sid = _opt_int(row.get("source_id"))
            if sid is not None:
                found.add(sid)
    return found


def _circular_interval_width(phases: np.ndarray, q: float = 0.95) -> float:
    """Shortest circular interval on [0, 1) containing fraction q of samples."""
    if phases.size == 0:
        return 1.0
    s = np.sort(np.mod(phases, 1.0))
    n = s.size
    k = max(1, min(n - 1, int(math.ceil(q * n))))
    ext = np.concatenate([s, s[:k] + 1.0])
    widths = ext[k:] - ext[:n]
    return float(np.min(widths))


def _thiele_innes_to_omega_i(
    a: np.ndarray, b: np.ndarray, f: np.ndarray, g: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Invert Thiele-Innes (A, B, F, G) to (omega_rad, inc_rad) nonlinearly."""
    u = 0.5 * (a * a + b * b + f * f + g * g)
    v = a * g - b * f
    disc = np.maximum(0.0, u * u - v * v)
    sqrt_disc = np.sqrt(disc)
    a0_sq = np.maximum(1e-18, u + sqrt_disc)
    cos_i = np.clip(v / a0_sq, -1.0, 1.0)
    inc = np.arccos(cos_i)
    w_plus_O = np.arctan2(b - f, a + g)
    # Gaia convention (Halbwachs+2023): tan(w-O) = (-B-F)/(A-G). The earlier
    # atan2(B+F, G-A) is off by pi, which put omega 90 deg off (GAIA-03).
    w_minus_O = np.arctan2(-b - f, a - g)
    omega = 0.5 * (w_plus_O + w_minus_O)
    return omega, inc


def compute_conjunction_mc(
    period: float,
    period_err: float | None,
    ecc: float | None,
    ecc_err: float | None,
    t_peri: float | None,
    t_peri_err: float | None,
    omega_deg: float | None,
    omega_err_deg: float | None,
    inc_deg: float | None,
    inc_err_deg: float | None,
    thiele_innes: tuple[float, float, float, float, float, float, float, float] | None = None,
    m1_msun: float | None = None,
    is_astro_spectro: bool = False,
    n_mc: int = 10_000,
    seed: int = 42,
    dt_epoch_d: float = TESS_MID_EPOCH_JD - GAIA_DR4_TREF_JD,
) -> dict[str, Any]:
    """Nonlinear MC propagation of Gaia DR4 orbital elements to conjunction W_95 and P_tr."""
    rng = np.random.default_rng(seed)
    p_err = max(0.0, period_err or 0.0)
    p_s = np.maximum(1.0, rng.normal(period, p_err, n_mc))
    e_nom = max(0.0, min(0.95, ecc or 0.0))
    e_err = max(0.0, ecc_err or 0.0)
    e_s = np.clip(rng.normal(e_nom, e_err, n_mc), 0.0, 0.95)
    tp_nom = t_peri or 0.0
    tp_err = max(0.0, t_peri_err or 0.0)
    tp_s = rng.normal(tp_nom, tp_err, n_mc)

    used_ti = False
    if thiele_innes is not None and all(v is not None for v in thiele_innes):
        a0, sa, b0, sb, f0, sf, g0, sg = thiele_innes
        a_s = rng.normal(a0, max(0.0, sa), n_mc)
        b_s = rng.normal(b0, max(0.0, sb), n_mc)
        f_s = rng.normal(f0, max(0.0, sf), n_mc)
        g_s = rng.normal(g0, max(0.0, sg), n_mc)
        omega_s, inc_s = _thiele_innes_to_omega_i(a_s, b_s, f_s, g_s)
        used_ti = True
    else:
        w_nom = math.radians(omega_deg or 0.0)
        w_err = math.radians(max(0.0, omega_err_deg or 180.0))
        omega_s = rng.normal(w_nom, w_err, n_mc)
        i_nom = math.radians(inc_deg if inc_deg is not None else 90.0)
        i_err = math.radians(max(0.0, inc_err_deg or 30.0))
        inc_s = np.clip(rng.normal(i_nom, i_err, n_mc), 0.0, math.pi)

    def _conj_w95(nu_s: np.ndarray) -> float:
        tan_half_e = np.sqrt((1.0 - e_s) / (1.0 + e_s)) * np.tan(0.5 * nu_s)
        ecc_anom = 2.0 * np.arctan(tan_half_e)
        mean_anom = ecc_anom - e_s * np.sin(ecc_anom)
        t_conj_0 = tp_s + (p_s / (2.0 * math.pi)) * mean_anom
        # Propagate integer cycles to representative archival TESS epoch
        n_cyc = round((dt_epoch_d - float(np.median(t_conj_0))) / period)
        t_conj_ep = t_conj_0 + n_cyc * p_s
        phases = (t_conj_ep - dt_epoch_d) / period
        return _circular_interval_width(phases, 0.95) * period

    w95_inf = _conj_w95(0.5 * math.pi - omega_s)
    w95_sup = _conj_w95(1.5 * math.pi - omega_s)
    # Thiele-Innes elements fix omega only modulo pi, so when they are used the
    # RV information of an AstroSpectroSB1 solution is not carried into omega_s
    # and the companion-in-front conjunction cannot be singled out. Keep both
    # conjunctions in that case (conservative: wider window, never a hidden target).
    single_conj = is_astro_spectro and not used_ti
    w95_single = w95_inf if single_conj else min(w95_inf, w95_sup)
    w95_eff = w95_inf if single_conj else min(period, w95_inf + w95_sup)
    p_over_w95 = period / max(w95_eff, 1e-6)

    # Geometric transit probability (MC impact parameter |b| <= 1)
    m_star = max(0.1, m1_msun or 1.0)
    r_star_rsun = m_star ** 0.8
    a_au = (m_star * (period / 365.25) ** 2) ** (1.0 / 3.0)
    a_over_rstar = (a_au * 215.032) / r_star_rsun
    r_conj_over_rstar = a_over_rstar * (1.0 - e_s * e_s) / np.maximum(0.05, 1.0 + e_s * np.sin(omega_s))
    b_mc = r_conj_over_rstar * np.abs(np.cos(inc_s))
    p_tr_mc = float(np.mean(b_mc <= 1.0))
    # Analytical fallback floor if MC has 0 hits due to finite sample size
    inc_med_deg = float(np.degrees(np.median(inc_s)))
    inc_std_deg = float(np.degrees(np.std(inc_s)))

    return {
        "used_thiele_innes": used_ti,
        "single_conjunction": single_conj,
        "w95_inf_d": round(w95_inf, 2),
        "w95_sup_d": round(w95_sup, 2),
        "w95_single_d": round(w95_single, 2),
        "w95_eff_d": round(w95_eff, 2),
        "p_over_w95": round(p_over_w95, 2),
        "p_tr_mc": round(p_tr_mc, 5),
        "a_au": round(a_au, 3),
        "a_over_rstar": round(a_over_rstar, 1),
        "inc_mc_med_deg": round(inc_med_deg, 2),
        "inc_mc_std_deg": round(inc_std_deg, 2),
    }


def query_tess_archival_sectors(ra: float, dec: float) -> list[int]:
    """Return sorted archival TESS sectors (<= ARCHIVAL_TESS_MAX_SECTOR) via tess-point."""
    from tess_stars2px import tess_stars2px_function_entry

    # Return order: id, ecl_lon, ecl_lat, sector, camera, ccd, col, row, scinfo.
    # Index 5 is the CCD number; reading it as the sector was a bug (GAIA-03).
    _, _, _, sectors, _, _, _, _, _ = tess_stars2px_function_entry(0, ra, dec)
    return sorted({int(s) for s in sectors if 1 <= int(s) <= ARCHIVAL_TESS_MAX_SECTOR})


def in_kepler_footprint(ra: float, dec: float) -> bool:
    """Approximate Kepler prime field bounding box check (Cygnus-Lyra)."""
    return 280.0 <= ra <= 302.0 and 36.0 <= dec <= 53.0


def classify_lane_a_orbit(
    dr4_period: float,
    dr4_period_err: float | None,
    m2_mj: float | None,
    m2_upper_mj: float | None,
    nea_planets: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compare a DR4 orbit on a known NEA host against all catalogued NEA planets on that host."""
    p_err = dr4_period_err or 0.0
    matched_exact: list[str] = []
    matched_harmonic: list[str] = []
    for pl in nea_planets:
        p_nea = pl.get("pl_orbper")
        if p_nea is None or p_nea <= 0:
            continue
        rel = abs(dr4_period - p_nea) / p_nea
        if rel <= 0.20 or abs(dr4_period - p_nea) <= 3.0 * p_err:
            matched_exact.append(pl["pl_name"])
        else:
            for mult in (0.5, 2.0):
                if abs(dr4_period - mult * p_nea) / (mult * p_nea) <= 0.10:
                    matched_harmonic.append(f"{pl['pl_name']} ({mult}x)")

    if matched_exact:
        classification = "known_nea_planet_match"
    elif matched_harmonic:
        classification = "known_nea_harmonic_match"
    elif m2_mj is not None and (m2_mj > 25.0 or (m2_upper_mj is not None and m2_upper_mj > 35.0)):
        classification = "stellar_or_bd_companion"
    elif m2_mj is not None and m2_mj <= 25.0:
        classification = "potentially_unreported_substellar"
    else:
        classification = "unmatched_no_nss_mass"

    return {
        "classification": classification,
        "matched_nea_planets": matched_exact,
        "matched_nea_harmonics": matched_harmonic,
    }


def build_freeze_manifest() -> dict[str, Any]:
    """The pre-registered Phase 4B cuts, queries and stop rules."""
    return {
        "authority": "CW-CR-024 / Q31 / OWNER-DIRECTIVE-2026-12-15",
        "frozen_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "zero_photometry_downloads": True,
        "workstream_4b1_lane_b": {
            "description": "Lane B Tier-1 high-significance bright nearby substellar archival overlap & window audit",
            "sql": LANE_B_TIER1_SQL,
            "cuts": {
                "g_max": 12.0,
                "d_max_pc": 200.0,
                "period_range_d": [50.0, 1000.0],
                "m2_max_mj": 25.0,
                "significance_min": 10.0,
                "alias_bands_excluded_d": [list(b) for b in ALIAS_BANDS],
                "exclude_nss_multiple_orbits": True,
                "exclude_confirmed_nea_hosts": True,
                "mechanical_ruwe_cut": False,
            },
            "stratification": ["P < 400 d vs P >= 400 d", "AstroSpectroSB1 vs Orbital/OrbitalAlternative"],
            "mc_samples": 10_000,
            "mc_seed": 42,
            "stop_rules": {
                "window_washout_w95_d": 60.0,
                "window_washout_frac": 0.70,
                "median_p_over_w95_min": 5.0,
                "expected_archival_transit_yield_min": 0.5,
            },
        },
        "workstream_4b2_lane_a": {
            "description": "Lane A known NEA planet hosts x DR4 substellar (m2 <= 25 M_J) and 50-1,000 d novelty audit",
            "nea_match_rel_tol": 0.20,
            "nea_match_sigma_tol": 3.0,
            "harmonic_factors": [0.5, 2.0],
            "harmonic_rel_tol": 0.10,
            "substellar_m2_max_mj": 25.0,
        },
    }


def write_freeze_manifest(out_dir: Path) -> tuple[Path, str]:
    """Freeze once; on later runs verify the frozen manifest instead of rewriting it.

    Rewriting would stamp a new frozen_utc after the look and defeat freeze-before-look.
    """
    manifest = build_freeze_manifest()
    mpath = out_dir / "phase4b-freeze-manifest.json"
    spath = out_dir / "phase4b-freeze-manifest.sha256"
    if mpath.exists():
        mbytes = mpath.read_bytes()
        sha = hashlib.sha256(mbytes).hexdigest()
        if spath.exists() and spath.read_text().split()[0] != sha:
            raise RuntimeError("Phase 4B freeze manifest does not match its recorded sha256")
        frozen = json.loads(mbytes)
        frozen.pop("frozen_utc", None)
        manifest.pop("frozen_utc", None)
        if frozen != json.loads(json.dumps(manifest)):
            raise RuntimeError("Code cuts/queries differ from the frozen Phase 4B manifest")
        return mpath, sha
    out_dir.mkdir(parents=True, exist_ok=True)
    mbytes = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    mpath.write_bytes(mbytes)
    sha = hashlib.sha256(mbytes).hexdigest()
    (out_dir / "phase4b-freeze-manifest.sha256").write_text(f"{sha}  {mpath.name}\n")
    return mpath, sha


def run_phase4b_audit(out_dir: Path = OUT_DIR) -> dict[str, Any]:
    t0 = time.monotonic()
    _, freeze_sha = write_freeze_manifest(out_dir)

    # 1. Fetch NEA confirmed planet catalogue (pscomppars) once
    nea_rows = _nea_query(
        "SELECT hostname, pl_name, gaia_dr3_id, pl_orbper, pl_bmassj, pl_radj, "
        "discoverymethod, tran_flag, rv_flag, st_mass, st_rad, sy_dist, sy_gaiamag "
        "FROM pscomppars WHERE gaia_dr3_id IS NOT NULL"
    )
    nea_by_sid: dict[int, list[dict[str, Any]]] = {}
    for row in nea_rows:
        m = re.search(r"(\d{10,20})", row.get("gaia_dr3_id", ""))
        if not m:
            continue
        sid = int(m.group(1))
        nea_by_sid.setdefault(sid, []).append(
            {
                "hostname": row.get("hostname", ""),
                "pl_name": row.get("pl_name", ""),
                "pl_orbper": _opt_float(row.get("pl_orbper")),
                "pl_bmassj": _opt_float(row.get("pl_bmassj")),
                "pl_radj": _opt_float(row.get("pl_radj")),
                "discoverymethod": row.get("discoverymethod", ""),
                "tran_flag": _opt_int(row.get("tran_flag")),
                "rv_flag": _opt_int(row.get("rv_flag")),
                "st_mass": _opt_float(row.get("st_mass")),
                "st_rad": _opt_float(row.get("st_rad")),
                "sy_dist": _opt_float(row.get("sy_dist")),
                "sy_gaiamag": _opt_float(row.get("sy_gaiamag")),
            }
        )
    nea_sids = set(nea_by_sid.keys())

    # 2. Workstream 4B-1: Lane B Tier-1 (sig >= 10)
    raw_b = _gaia_query(LANE_B_TIER1_SQL, timeout=180)
    by_sid_b: dict[int, list[dict[str, str]]] = {}
    for r in raw_b:
        sid = _opt_int(r.get("source_id"))
        if sid is not None:
            by_sid_b.setdefault(sid, []).append(r)

    all_b_sids = sorted(by_sid_b.keys())
    b_multi_sids = _fetch_id_set("gaiadr4.nss_multiple_orbits", all_b_sids)
    b_dr3_sids = _fetch_id_set("gaiadr3.nss_two_body_orbit", all_b_sids)
    b_resolved_sids = _fetch_id_set("gaiadr4.nss_resolved_pair", all_b_sids)

    lane_b_excluded: list[dict[str, Any]] = []
    lane_b_targets: list[dict[str, Any]] = []

    for sid in all_b_sids:
        rows = sorted(
            by_sid_b[sid],
            key=lambda x: (
                SOLUTION_PRIORITY.get(x.get("solution_type", ""), 99),
                -(_opt_float(x.get("significance")) or 0.0),
            ),
        )
        primary = rows[0]
        sol_types = sorted({r.get("solution_type", "") for r in rows})
        period = _opt_float(primary.get("period")) or 0.0
        reasons: list[str] = []
        if is_in_alias_band(period):
            reasons.append("annual_alias_band")
        if sid in b_multi_sids:
            reasons.append("nss_multiple_orbits")
        if sid in nea_sids:
            reasons.append("confirmed_nea_host")

        if reasons:
            lane_b_excluded.append(
                {
                    "source_id": sid,
                    "solution_types": sol_types,
                    "period_d": round(period, 3),
                    "reasons": reasons,
                }
            )
            continue

        ra = _opt_float(primary.get("ra")) or 0.0
        dec = _opt_float(primary.get("dec")) or 0.0
        plx = _opt_float(primary.get("parallax")) or 1.0
        dist_pc = 1000.0 / plx
        m1 = _opt_float(primary.get("m1"))
        m2 = _opt_float(primary.get("m2"))
        m2_upper = _opt_float(primary.get("m2_upper"))
        is_asb1 = primary.get("solution_type") == "AstroSpectroSB1"

        ti_vals = (
            _opt_float(primary.get("a_thiele_innes")),
            _opt_float(primary.get("a_thiele_innes_error")),
            _opt_float(primary.get("b_thiele_innes")),
            _opt_float(primary.get("b_thiele_innes_error")),
            _opt_float(primary.get("f_thiele_innes")),
            _opt_float(primary.get("f_thiele_innes_error")),
            _opt_float(primary.get("g_thiele_innes")),
            _opt_float(primary.get("g_thiele_innes_error")),
        )
        ti_tuple = ti_vals if all(v is not None for v in ti_vals) else None

        mc = compute_conjunction_mc(
            period=period,
            period_err=_opt_float(primary.get("period_error")),
            ecc=_opt_float(primary.get("eccentricity")),
            ecc_err=_opt_float(primary.get("eccentricity_error")),
            t_peri=_opt_float(primary.get("t_periastron")),
            t_peri_err=_opt_float(primary.get("t_periastron_error")),
            omega_deg=_opt_float(primary.get("arg_periastron")),
            omega_err_deg=_opt_float(primary.get("arg_periastron_error")),
            inc_deg=_opt_float(primary.get("inclination")),
            inc_err_deg=_opt_float(primary.get("inclination_error")),
            thiele_innes=ti_tuple,
            m1_msun=m1,
            is_astro_spectro=is_asb1,
            n_mc=10_000,
            seed=42 + (sid % 100_000),
        )

        tess_sectors = query_tess_archival_sectors(ra, dec)
        f_cov_tess = min(1.0, (len(tess_sectors) * TESS_SECTOR_DAYS) / max(period, 1.0))
        kepler_fp = in_kepler_footprint(ra, dec)
        exp_tr = mc["p_tr_mc"] * f_cov_tess

        lane_b_targets.append(
            {
                "source_id": sid,
                "solution_type": primary.get("solution_type"),
                "all_solution_types": sol_types,
                "in_dr3_nss": sid in b_dr3_sids,
                "in_resolved_pair": sid in b_resolved_sids,
                "ra": round(ra, 6),
                "dec": round(dec, 6),
                "g_mag": round(_opt_float(primary.get("phot_g_mean_mag")) or 0.0, 3),
                "bp_rp": _opt_float(primary.get("bp_rp")),
                "dist_pc": round(dist_pc, 2),
                "period_d": round(period, 3),
                "period_err_d": _opt_float(primary.get("period_error")),
                "period_stratum": "50-400d" if period < 400.0 else "400-1000d",
                "ecc": _opt_float(primary.get("eccentricity")),
                "inclination_deg": _opt_float(primary.get("inclination")),
                "inclination_err_deg": _opt_float(primary.get("inclination_error")),
                "significance": round(_opt_float(primary.get("significance")) or 0.0, 2),
                "gof": _opt_float(primary.get("gof")),
                "tuwe": _opt_float(primary.get("tuwe")),
                "astrometric_jitter": _opt_float(primary.get("astrometric_jitter")),
                "ruwe_diagnostic_only": _opt_float(primary.get("ruwe")),
                "ipd_frac_multi_peak": _opt_int(primary.get("ipd_frac_multi_peak")),
                "m1_msun": m1,
                "m2_mj": round(m2 * MJUP_PER_MSUN, 2) if m2 is not None else None,
                "m2_upper_mj": round(m2_upper * MJUP_PER_MSUN, 2) if m2_upper is not None else None,
                "fluxratio": _opt_float(primary.get("fluxratio")),
                "exoplanet_hrd_proba": _opt_float(primary.get("exoplanet_candidate_hrd_proba")),
                "lowmass_hrd_proba": _opt_float(primary.get("lowmass_candidate_hrd_proba")),
                "rv_n_good_obs": _opt_int(primary.get("rv_n_good_obs_primary")),
                "k1_kms": _opt_float(primary.get("semi_amplitude_primary")),
                "k1_err_kms": _opt_float(primary.get("semi_amplitude_primary_error")),
                "mc": mc,
                "tess_archival_sectors": tess_sectors,
                "n_tess_sectors": len(tess_sectors),
                "f_cov_tess": round(f_cov_tess, 4),
                "in_kepler_footprint": kepler_fp,
                "expected_archival_transit": round(exp_tr, 5),
            }
        )

    def _summarize_stratum(items: list[dict[str, Any]]) -> dict[str, Any]:
        if not items:
            return {"n": 0}
        w95_effs = [x["mc"]["w95_eff_d"] for x in items]
        p_over_w = [x["mc"]["p_over_w95"] for x in items]
        wash60 = sum(1 for w in w95_effs if w > 60.0)
        wash90 = sum(1 for w in w95_effs if w > 90.0)
        sum_ptr = sum(x["mc"]["p_tr_mc"] for x in items)
        sum_exp = sum(x["expected_archival_transit"] for x in items)
        return {
            "n": len(items),
            "median_w95_eff_d": round(float(np.median(w95_effs)), 2),
            "median_p_over_w95": round(float(np.median(p_over_w)), 2),
            "n_w95_gt_60d": wash60,
            "frac_w95_gt_60d": round(wash60 / len(items), 4),
            "n_w95_gt_90d": wash90,
            "sum_p_tr": round(sum_ptr, 4),
            "sum_expected_archival_transit": round(sum_exp, 4),
        }

    lane_b_summary = {
        "raw_distinct_sig_ge_10": len(all_b_sids),
        "excluded_count": len(lane_b_excluded),
        "surviving_tier1_count": len(lane_b_targets),
        "overall": _summarize_stratum(lane_b_targets),
        "by_period": {
            "50-400d": _summarize_stratum([x for x in lane_b_targets if x["period_stratum"] == "50-400d"]),
            "400-1000d": _summarize_stratum([x for x in lane_b_targets if x["period_stratum"] == "400-1000d"]),
        },
        "by_solution_type": {
            st: _summarize_stratum([x for x in lane_b_targets if x["solution_type"] == st])
            for st in sorted({x["solution_type"] for x in lane_b_targets})
        },
        "kill_rule_window_washout_triggered": (
            _summarize_stratum(lane_b_targets).get("frac_w95_gt_60d", 1.0) > 0.70
            or _summarize_stratum(lane_b_targets).get("median_p_over_w95", 0.0) < 5.0
        ) if lane_b_targets else True,
        "kill_rule_expected_yield_lt_0_5": (
            _summarize_stratum(lane_b_targets).get("sum_expected_archival_transit", 0.0) < 0.5
        ) if lane_b_targets else True,
    }

    # 3. Workstream 4B-2: Lane A Known NEA Planet Hosts x DR4 Novelty Audit
    nea_sid_list = sorted(nea_sids)
    lane_a_rows: list[dict[str, str]] = []
    for i in range(0, len(nea_sid_list), 350):
        chunk = ",".join(str(x) for x in nea_sid_list[i : i + 350])
        q = (
            "SELECT o.source_id, o.solution_type, o.period, o.period_error, "
            "o.eccentricity, o.inclination, o.inclination_error, o.significance, "
            "o.semi_amplitude_primary, o.rv_n_good_obs_primary, o.astrometric_jitter, "
            "m.m1, m.m2, m.m2_lower, m.m2_upper, m.fluxratio, "
            "m.exoplanet_candidate_hrd_proba, m.lowmass_candidate_hrd_proba "
            "FROM gaiadr4.nss_two_body_orbit o "
            "LEFT JOIN gaiadr4.nss_masses m ON o.source_id = m.source_id "
            f"WHERE o.source_id IN ({chunk}) "
            "AND ((o.period BETWEEN 50 AND 1000) OR (m.m2 IS NOT NULL AND m.m2 <= 0.02387))"
        )
        lane_a_rows.extend(_gaia_query(q, timeout=120))

    a_sids = sorted({_opt_int(r.get("source_id")) for r in lane_a_rows if _opt_int(r.get("source_id")) is not None})
    a_dr3_sids = _fetch_id_set("gaiadr3.nss_two_body_orbit", a_sids)
    a_multi_sids = _fetch_id_set("gaiadr4.nss_multiple_orbits", a_sids)

    by_sid_a: dict[int, list[dict[str, str]]] = {}
    for r in lane_a_rows:
        sid = _opt_int(r.get("source_id"))
        if sid is not None:
            by_sid_a.setdefault(sid, []).append(r)

    lane_a_records: list[dict[str, Any]] = []
    class_counts: dict[str, int] = {}
    for sid in a_sids:
        rows = sorted(
            by_sid_a[sid],
            key=lambda x: (
                SOLUTION_PRIORITY.get(x.get("solution_type", ""), 99),
                -(_opt_float(x.get("significance")) or 0.0),
            ),
        )
        primary = rows[0]
        p_dr4 = _opt_float(primary.get("period")) or 0.0
        p_err = _opt_float(primary.get("period_error"))
        m2 = _opt_float(primary.get("m2"))
        m2_upper = _opt_float(primary.get("m2_upper"))
        m2_mj = round(m2 * MJUP_PER_MSUN, 2) if m2 is not None else None
        m2_upper_mj = round(m2_upper * MJUP_PER_MSUN, 2) if m2_upper is not None else None

        nea_pls = nea_by_sid[sid]
        cls = classify_lane_a_orbit(p_dr4, p_err, m2_mj, m2_upper_mj, nea_pls)
        c = cls["classification"]
        class_counts[c] = class_counts.get(c, 0) + 1

        lane_a_records.append(
            {
                "source_id": sid,
                "hostname": nea_pls[0]["hostname"],
                "nea_planets": [
                    {
                        "pl_name": p["pl_name"],
                        "pl_orbper": p["pl_orbper"],
                        "pl_bmassj": p["pl_bmassj"],
                        "method": p["discoverymethod"],
                        "tran_flag": p["tran_flag"],
                        "rv_flag": p["rv_flag"],
                    }
                    for p in nea_pls
                ],
                "solution_type": primary.get("solution_type"),
                "all_solution_types": sorted({r.get("solution_type", "") for r in rows}),
                "in_dr3_nss": sid in a_dr3_sids,
                "in_multiple_orbits": sid in a_multi_sids,
                "period_d": round(p_dr4, 3),
                "period_err_d": p_err,
                "ecc": _opt_float(primary.get("eccentricity")),
                "inclination_deg": _opt_float(primary.get("inclination")),
                "significance": round(_opt_float(primary.get("significance")) or 0.0, 2),
                "m2_mj": m2_mj,
                "m2_upper_mj": m2_upper_mj,
                "fluxratio": _opt_float(primary.get("fluxratio")),
                "exoplanet_hrd_proba": _opt_float(primary.get("exoplanet_candidate_hrd_proba")),
                "lowmass_hrd_proba": _opt_float(primary.get("lowmass_candidate_hrd_proba")),
                "rv_n_good_obs": _opt_int(primary.get("rv_n_good_obs_primary")),
                "sy_dist_pc": nea_pls[0]["sy_dist"],
                "sy_gaiamag": nea_pls[0]["sy_gaiamag"],
                **cls,
            }
        )

    unreported_substellar = [
        r for r in lane_a_records if r["classification"] == "potentially_unreported_substellar"
    ]

    result = {
        "authority": "CW-CR-024 / Q31 / OWNER-DIRECTIVE-2026-12-15",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "elapsed_s": round(time.monotonic() - t0, 2),
        "freeze_manifest_sha256": freeze_sha,
        "zero_photometry_downloads": True,
        "nea_hosts_with_gaia_id": len(nea_sids),
        "workstream_4b1_lane_b": {
            "summary": lane_b_summary,
            "excluded": lane_b_excluded,
            "targets": lane_b_targets,
        },
        "workstream_4b2_lane_a": {
            "summary": {
                "total_distinct_hosts_audited": len(lane_a_records),
                "classification_counts": class_counts,
                "n_substellar_m2_le_25mj": sum(1 for r in lane_a_records if r["m2_mj"] is not None and r["m2_mj"] <= 25.0),
                "n_potentially_unreported_substellar": len(unreported_substellar),
                "n_new_vs_dr3_nss": sum(1 for r in lane_a_records if not r["in_dr3_nss"]),
            },
            "potentially_unreported_substellar": unreported_substellar,
            "all_records": lane_a_records,
        },
    }

    out_path = out_dir / "phase4b-gaia-audit.json"
    out_bytes = (json.dumps(result, indent=2, sort_keys=True) + "\n").encode()
    out_path.write_bytes(out_bytes)
    out_sha = hashlib.sha256(out_bytes).hexdigest()
    (out_dir / "phase4b-gaia-audit.sha256").write_text(f"{out_sha}  {out_path.name}\n")
    return result


if __name__ == "__main__":
    res = run_phase4b_audit()
    print(json.dumps({
        "elapsed_s": res["elapsed_s"],
        "lane_b_summary": res["workstream_4b1_lane_b"]["summary"],
        "lane_a_summary": res["workstream_4b2_lane_a"]["summary"],
    }, indent=2))
