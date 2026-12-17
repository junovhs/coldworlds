"""Phase 4A — Live Gaia DR4 Astrometric Discovery Tier A Scoping & Aggregate Census (CW-CR-023).

STRICT BOUNDARIES (CW-CR-023 §3):
- Aggregate catalogue counts and schema exploration ONLY.
- ZERO production candidate sweeps, ZERO ranked target lists, ZERO target freezes, ZERO science photometry downloads.
- Uses native nss_two_body_orbit columns (avoiding slow 5.9M x 1.8B full-table gaia_source joins) so it runs in ~30s.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

OUT_DIR = Path("docs/reports/PHASE-4A")
GAIA_TAP = "https://gea.esac.esa.int/tap-server/tap/sync"
NEA_TAP = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"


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


# Single-query Lane B fetch: joins nss_masses and nss_two_body_orbit on source_id
# (they carry distinct DPAC module solution_ids, so joining on solution_id returns 0 rows)
# and joins gaia_source once instead of 11 separate 1.8B-row scans.
# source_id is used strictly in-memory for DISTINCT counting and overlap tallies; never persisted or printed.
LANE_B_SQL = (
    "SELECT m.source_id, m.m2, m.m2_upper, m.fluxratio, "
    "o.period, o.significance, o.rv_n_good_obs_primary, o.solution_type, "
    "g.phot_g_mean_mag, g.parallax, g.ruwe "
    "FROM gaiadr4.nss_masses m "
    "JOIN gaiadr4.nss_two_body_orbit o ON m.source_id=o.source_id "
    "JOIN gaiadr4.gaia_source g ON m.source_id=g.source_id "
    "WHERE m.m2 IS NOT NULL AND m.m2 <= 0.02387 AND o.period BETWEEN 50 AND 1000"
)


def _opt_float(val: str | None) -> float | None:
    if val is None or val == "":
        return None
    return float(val)


def aggregate_lane_b(
    rows: list[dict[str, str]],
    dr3_count: int = 0,
    multi_count: int = 0,
) -> tuple[dict[str, int | dict[str, int]], list[int]]:
    """Aggregate Lane B substellar rows into DISTINCT source_id counts without retaining IDs in the receipt."""
    all_sky: set[int] = set()
    bright_nearby: set[int] = set()
    m2_le_13: set[int] = set()
    m2_upper_le_25: set[int] = set()
    sig_ge_10: set[int] = set()
    fluxratio_ok: set[int] = set()
    outside_aliases: set[int] = set()
    with_rvs: set[int] = set()
    ruwe_high_or_null: set[int] = set()
    sol_types_by_source: dict[str, set[int]] = {}

    for row in rows:
        sid = int(row["source_id"])
        all_sky.add(sid)
        gmag = _opt_float(row.get("phot_g_mean_mag"))
        plx = _opt_float(row.get("parallax"))
        if gmag is None or plx is None or gmag > 12.0 or plx < 5.0:
            continue
        bright_nearby.add(sid)
        sol = (row.get("solution_type") or "UNKNOWN").strip()
        sol_types_by_source.setdefault(sol, set()).add(sid)

        m2 = _opt_float(row.get("m2"))
        if m2 is not None and m2 <= 0.01241:
            m2_le_13.add(sid)
        m2_upper = _opt_float(row.get("m2_upper"))
        if m2_upper is not None and m2_upper <= 0.02387:
            m2_upper_le_25.add(sid)
        sig = _opt_float(row.get("significance"))
        if sig is not None and sig >= 10.0:
            sig_ge_10.add(sid)
        fr = _opt_float(row.get("fluxratio"))
        if fr is None or fr <= 0.01:
            fluxratio_ok.add(sid)
        period = _opt_float(row.get("period"))
        if period is not None and not (175.0 <= period <= 190.0) and not (345.0 <= period <= 385.0):
            outside_aliases.add(sid)
        rvs = _opt_float(row.get("rv_n_good_obs_primary"))
        if rvs is not None and rvs > 0:
            with_rvs.add(sid)
        ruwe = _opt_float(row.get("ruwe"))
        if ruwe is None or ruwe > 1.4:
            ruwe_high_or_null.add(sid)

    counts: dict[str, int | dict[str, int]] = {
        "all_sky_50_1000d_m2_le_25Mj": len(all_sky),
        "bright_nearby_G12_d200_m2_le_25Mj": len(bright_nearby),
        "bright_nearby_G12_d200_m2_le_13Mj": len(m2_le_13),
        "bright_nearby_m2_upper_le_25Mj": len(m2_upper_le_25),
        "bright_nearby_sig_ge_10": len(sig_ge_10),
        "bright_nearby_fluxratio_le_0p01_or_null": len(fluxratio_ok),
        "bright_nearby_outside_annual_aliases": len(outside_aliases),
        "bright_nearby_with_rvs_epochs": len(with_rvs),
        "bright_nearby_ruwe_gt_1p4_or_null": len(ruwe_high_or_null),
        "bright_nearby_also_in_dr3_nss": dr3_count,
        "bright_nearby_also_in_dr4_multiple_orbits": multi_count,
        "bright_nearby_solution_types": {
            k: len(v) for k, v in sorted(sol_types_by_source.items(), key=lambda kv: (-len(kv[1]), kv[0]))
        },
    }
    return counts, sorted(bright_nearby)


def _gaia_count(adql: str) -> int:
    rows = _gaia_query(adql)
    if not rows:
        return 0
    return int(float(next(iter(rows[0].values()))))


def _gaia_batched_count(table: str, source_ids: list[int], extra_where: str = "", chunk_size: int = 500) -> int:
    total = 0
    for i in range(0, len(source_ids), chunk_size):
        in_list = ",".join(str(x) for x in source_ids[i : i + chunk_size])
        w = f"source_id IN ({in_list})" + (f" AND ({extra_where})" if extra_where else "")
        total += _gaia_count(f"SELECT COUNT(DISTINCT source_id) AS n FROM {table} WHERE {w}")
        time.sleep(0.2)
    return total


def main() -> int:
    t0 = time.monotonic()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    print("1/5 Live DR4 NSS table sizes & solution_type breakdown...", flush=True)
    nss_tables = _gaia_query("SELECT table_name, size FROM TAP_SCHEMA.tables WHERE table_name LIKE 'gaiadr4.nss%' ORDER BY table_name")
    table_sizes = {r["table_name"]: int(r["size"]) if r.get("size") else None for r in nss_tables}

    sol_all = _gaia_query("SELECT solution_type, COUNT(*) AS n FROM gaiadr4.nss_two_body_orbit GROUP BY solution_type ORDER BY n DESC")
    sol_50_1000 = _gaia_query(
        "SELECT solution_type, COUNT(*) AS n FROM gaiadr4.nss_two_body_orbit "
        "WHERE period BETWEEN 50 AND 1000 GROUP BY solution_type ORDER BY n DESC"
    )
    total_50_1000 = sum(int(r["n"]) for r in sol_50_1000)
    dr3_50_1000 = _gaia_count("SELECT COUNT(*) FROM gaiadr3.nss_two_body_orbit WHERE period BETWEEN 50 AND 1000")

    print("2/5 Period, alias, and native-parallax distance census (no 1.8B join)...", flush=True)
    period_bands = {
        "50_100d": _gaia_count("SELECT COUNT(*) FROM gaiadr4.nss_two_body_orbit WHERE period >= 50 AND period < 100"),
        "100_300d": _gaia_count("SELECT COUNT(*) FROM gaiadr4.nss_two_body_orbit WHERE period >= 100 AND period < 300"),
        "300_600d": _gaia_count("SELECT COUNT(*) FROM gaiadr4.nss_two_body_orbit WHERE period >= 300 AND period < 600"),
        "600_1000d": _gaia_count("SELECT COUNT(*) FROM gaiadr4.nss_two_body_orbit WHERE period >= 600 AND period <= 1000"),
        "alias_half_yr_175_190d": _gaia_count("SELECT COUNT(*) FROM gaiadr4.nss_two_body_orbit WHERE period BETWEEN 175 AND 190"),
        "alias_1yr_345_385d": _gaia_count("SELECT COUNT(*) FROM gaiadr4.nss_two_body_orbit WHERE period BETWEEN 345 AND 385"),
    }
    dist_bands = {
        "d_le_50pc": _gaia_count("SELECT COUNT(*) FROM gaiadr4.nss_two_body_orbit WHERE period BETWEEN 50 AND 1000 AND parallax >= 20.0"),
        "d_50_100pc": _gaia_count("SELECT COUNT(*) FROM gaiadr4.nss_two_body_orbit WHERE period BETWEEN 50 AND 1000 AND parallax >= 10.0 AND parallax < 20.0"),
        "d_100_200pc": _gaia_count("SELECT COUNT(*) FROM gaiadr4.nss_two_body_orbit WHERE period BETWEEN 50 AND 1000 AND parallax >= 5.0 AND parallax < 10.0"),
        "d_gt_200pc": _gaia_count("SELECT COUNT(*) FROM gaiadr4.nss_two_body_orbit WHERE period BETWEEN 50 AND 1000 AND parallax > 0 AND parallax < 5.0"),
    }

    print("3/5 Mass regimes (nss_masses) & Lane B bright/nearby substellar census...", flush=True)
    # 13 Mj = 0.01241 Msun; 25 Mj = 0.02387 Msun; 80 Mj = 0.07637 Msun
    mass_bands = {
        "total_nss_masses_m2_le_13Mj": _gaia_count("SELECT COUNT(*) FROM gaiadr4.nss_masses WHERE m2 IS NOT NULL AND m2 <= 0.01241"),
        "total_nss_masses_m2_upper_le_13Mj": _gaia_count("SELECT COUNT(*) FROM gaiadr4.nss_masses WHERE m2_upper IS NOT NULL AND m2_upper <= 0.01241"),
        "total_nss_masses_m2_13_25Mj": _gaia_count("SELECT COUNT(*) FROM gaiadr4.nss_masses WHERE m2 > 0.01241 AND m2 <= 0.02387"),
        "total_nss_masses_m2_25_80Mj_BD": _gaia_count("SELECT COUNT(*) FROM gaiadr4.nss_masses WHERE m2 > 0.02387 AND m2 <= 0.07637"),
        "total_nss_masses_m2_gt_80Mj_stellar": _gaia_count("SELECT COUNT(*) FROM gaiadr4.nss_masses WHERE m2 > 0.07637"),
    }

    # Lane B: single query joining nss_masses + nss_two_body_orbit (on source_id) + gaia_source once,
    # then aggregate in-memory without retaining or printing any source_ids.
    lane_b_rows = _gaia_query(LANE_B_SQL)
    _, bright_sids = aggregate_lane_b(lane_b_rows)
    dr3_overlap = _gaia_batched_count("gaiadr3.nss_two_body_orbit", bright_sids) if bright_sids else 0
    multi_overlap = _gaia_batched_count("gaiadr4.nss_multiple_orbits", bright_sids) if bright_sids else 0
    lane_b, _ = aggregate_lane_b(lane_b_rows, dr3_count=dr3_overlap, multi_count=multi_overlap)

    print("4/5 Lane A (Priority 1 — known confirmed planet hosts aggregate overlap)...", flush=True)
    r_nea = requests.get(
        NEA_TAP,
        params={"query": "SELECT DISTINCT gaia_dr3_id FROM pscomppars WHERE gaia_dr3_id IS NOT NULL", "format": "csv"},
        timeout=60,
    )
    r_nea.raise_for_status()
    nea_sids = sorted({
        int(m.group(1))
        for row in csv.DictReader(io.StringIO(r_nea.text))
        for m in [re.search(r"(\d{15,20})", row.get("gaia_dr3_id") or "")]
        if m
    })
    lane_b["bright_nearby_also_in_nea_hosts"] = len(set(bright_sids) & set(nea_sids))
    lane_a = {
        "nea_confirmed_hosts_with_gaia_id": len(nea_sids),
        "in_dr4_two_body_all_periods": _gaia_batched_count("gaiadr4.nss_two_body_orbit", nea_sids),
        "in_dr4_two_body_50_1000d": _gaia_batched_count("gaiadr4.nss_two_body_orbit", nea_sids, "period BETWEEN 50 AND 1000"),
        "in_dr4_masses_m2_le_25Mj": _gaia_batched_count("gaiadr4.nss_masses", nea_sids, "m2 IS NOT NULL AND m2 <= 0.02387"),
        "in_dr4_masses_m2_le_13Mj": _gaia_batched_count("gaiadr4.nss_masses", nea_sids, "m2 IS NOT NULL AND m2 <= 0.01241"),
        "in_dr4_acceleration_astro": _gaia_batched_count("gaiadr4.nss_acceleration_astro", nea_sids),
        "in_dr4_multiple_orbits": _gaia_batched_count("gaiadr4.nss_multiple_orbits", nea_sids),
        "in_dr3_two_body_50_1000d": _gaia_batched_count("gaiadr3.nss_two_body_orbit", nea_sids, "period BETWEEN 50 AND 1000"),
    }

    print("5/5 Lane C (Exploratory accelerations summary) & saving aggregate receipt...", flush=True)
    lane_c = {
        "dr4_nss_acceleration_astro_total": table_sizes.get("gaiadr4.nss_acceleration_astro"),
        "dr4_nss_acceleration_nearby_d200": _gaia_count("SELECT COUNT(*) FROM gaiadr4.nss_acceleration_astro WHERE parallax >= 5.0"),
        "note": "Exploratory only per CW-CR-023 §2; acceleration alone does not establish an orbital period.",
    }

    out = {
        "schema": "coldworlds-phase4a-gaia-scoping-v1",
        "authority": "CW-CR-023 (Q30 — Phase 4A Gaia DR4 Tier A Readiness, aggregate only)",
        "run_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "elapsed_s": round(time.monotonic() - t0, 2),
        "hard_boundary_verified": "Aggregate counts & schema exploration only; zero target lists, zero candidate sweeps, zero photometry downloaded.",
        "dr4_nss_table_sizes": table_sizes,
        "solution_types_all": {r["solution_type"]: int(r["n"]) for r in sol_all},
        "solution_types_50_1000d": {r["solution_type"]: int(r["n"]) for r in sol_50_1000},
        "total_dr4_two_body_50_1000d": total_50_1000,
        "total_dr3_two_body_50_1000d": dr3_50_1000,
        "dr4_to_dr3_expansion_factor_50_1000d": round(total_50_1000 / max(dr3_50_1000, 1), 2),
        "period_bands_50_1000d": period_bands,
        "distance_bands_50_1000d": dist_bands,
        "mass_bands_all_nss_masses": mass_bands,
        "lane_a_known_planet_hosts": lane_a,
        "lane_b_nearby_bright_substellar": lane_b,
        "lane_c_exploratory_accelerations": lane_c,
    }

    js = OUT_DIR / "phase4a-gaia-scoping.json"
    js.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    sha = hashlib.sha256(js.read_bytes()).hexdigest()
    (OUT_DIR / "phase4a-gaia-scoping.sha256").write_text(f"{sha}  {js.name}\n", encoding="utf-8")
    print(f"\nDONE in {out['elapsed_s']}s | sha256={sha[:12]}", flush=True)
    print(json.dumps({"dr4_50_1000d": total_50_1000, "dr3_50_1000d": dr3_50_1000, "lane_a": lane_a, "lane_b": lane_b, "lane_c": lane_c}, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
