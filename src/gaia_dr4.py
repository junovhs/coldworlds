"""Live ESA Gaia DR4 (with explicit DR3 fallback) TAP astrometry, neighbourhood, and NSS client.

Implements CW-EO-002 Workstream A:
  - Queries live ESA Gaia TAP (https://gea.esac.esa.int/tap-server/tap/sync) for gaiadr4 tables:
    gaiadr4.gaia_source, gaiadr4.nss_two_body_orbit, gaiadr4.nss_acceleration_astro, gaiadr4.nss_masses.
  - Never silently substitutes catalogues: if gaiadr4 is unavailable on the live endpoint, explicitly
    records fallback_used=True, fallback_reason, and release="gaiadr3".
  - Returns target astrometry (source_id, parallax, pmra, pmdec, phot_g_mean_mag, ruwe,
    astrometric_excess_noise), resolved neighbours within 30" (sep_arcsec, delta_g, parallax, pm),
    NSS records with per-table status, and full provenance (release, tables_queried, queried_utc).
"""
from __future__ import annotations

import csv
import io
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

GAIA_TAP_URL = "https://gea.esac.esa.int/tap-server/tap/sync"
USER_AGENT = "ColdWorlds/0.2 (https://github.com/junovhs/coldworlds)"

NSS_TABLES = {
    "gaiadr4": (
        "gaiadr4.nss_two_body_orbit",
        "gaiadr4.nss_acceleration_astro",
        "gaiadr4.nss_masses",
    ),
    "gaiadr3": (
        "gaiadr3.nss_two_body_orbit",
        "gaiadr3.nss_acceleration_astro",
    ),
}

FLOAT_COLS = (
    "ra", "dec", "parallax", "parallax_error", "pmra", "pmdec",
    "phot_g_mean_mag", "ruwe", "astrometric_excess_noise",
    "astrometric_excess_noise_sig", "sep_arcsec",
)


def query_adql(adql: str, timeout: int = 30, retries: int = 2) -> list[dict[str, str]]:
    """Execute a synchronous ADQL query against the live ESA Gaia TAP server with 503/429 backoff."""
    for attempt in range(retries + 1):
        resp = requests.post(
            GAIA_TAP_URL,
            data={
                "REQUEST": "doQuery",
                "LANG": "ADQL",
                "FORMAT": "csv",
                "QUERY": adql,
            },
            headers={"User-Agent": USER_AGENT},
            timeout=timeout,
        )
        if resp.status_code in (429, 502, 503, 504) and attempt < retries:
            time.sleep(1.5 * (attempt + 1))
            continue
        resp.raise_for_status()
        reader = csv.DictReader(io.StringIO(resp.text))
        return list(reader)
    return []


def _cast_floats(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    for r in rows:
        for k in FLOAT_COLS:
            if r.get(k) not in (None, ""):
                try:
                    r[k] = float(r[k])
                except ValueError:
                    pass
    return rows


def cone_search(
    ra_deg: float,
    dec_deg: float,
    radius_arcsec: float = 30.0,
    release: str = "gaiadr4",
    top: int = 25,
    timeout: int = 30,
) -> list[dict[str, Any]]:
    """Query <release>.gaia_source around (ra_deg, dec_deg), ordered by angular separation."""
    radius_deg = radius_arcsec / 3600.0
    table = f"{release}.gaia_source"
    adql = (
        f"SELECT TOP {int(top)} source_id, ra, dec, parallax, parallax_error, pmra, pmdec, "
        "phot_g_mean_mag, ruwe, astrometric_excess_noise, "
        f"DISTANCE(POINT('ICRS', ra, dec), POINT('ICRS', {ra_deg:.7f}, {dec_deg:.7f})) * 3600.0 AS sep_arcsec "
        f"FROM {table} "
        f"WHERE 1=CONTAINS(POINT('ICRS', ra, dec), CIRCLE('ICRS', {ra_deg:.7f}, {dec_deg:.7f}, {radius_deg:.7f})) "
        "ORDER BY sep_arcsec ASC"
    )
    return _cast_floats(query_adql(adql, timeout=timeout))


def cone_search_dr4(ra_deg: float, dec_deg: float, radius_arcsec: float = 3.0) -> list[dict[str, Any]]:
    """Backwards-compatible DR4 cone search wrapper."""
    return cone_search(ra_deg, dec_deg, radius_arcsec=radius_arcsec, release="gaiadr4", top=5)


def check_nss_companion(
    source_id: int | str,
    release: str = "gaiadr4",
    timeout: int = 30,
) -> dict[str, Any]:
    """Check non-single-star orbit, acceleration, and companion-mass tables with per-table status."""
    sid = int(source_id)
    tables = NSS_TABLES.get(release, NSS_TABLES["gaiadr4"])
    records: dict[str, list[dict[str, str]]] = {}
    status: dict[str, str] = {}
    for tbl in tables:
        adql = f"SELECT TOP 5 * FROM {tbl} WHERE source_id = {sid}"
        try:
            records[tbl] = query_adql(adql, timeout=timeout)
            status[tbl] = "ok"
        except requests.exceptions.Timeout:
            records[tbl] = []
            status[tbl] = "timeout"
        except Exception as e:
            records[tbl] = []
            status[tbl] = f"error: {type(e).__name__}"
    return {"records": records, "table_status": status}


def enrich_target(
    ra_deg: float,
    dec_deg: float,
    kic: int | None = None,
    expected_source_id: int | str | None = None,
    radius_arcsec: float = 30.0,
    cache_dir: str | Path | None = None,
    timeout: int = 30,
) -> dict[str, Any]:
    """Query target astrometry, 30\" resolved neighbourhood, and NSS records with explicit provenance & caching."""
    cache_path = Path(cache_dir) / f"{int(kic)}.json" if (cache_dir and kic is not None) else None
    if cache_path and cache_path.exists():
        return json.loads(cache_path.read_text())

    queried_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    release = "gaiadr4"
    fallback_used = False
    fallback_reason = None

    try:
        rows = cone_search(ra_deg, dec_deg, radius_arcsec=radius_arcsec, release="gaiadr4", timeout=timeout)
    except requests.exceptions.Timeout as e:
        return {
            "status": "timeout",
            "release": "gaiadr4",
            "fallback_used": False,
            "error": f"Timeout querying gaiadr4.gaia_source: {e}",
            "queried_utc": queried_utc,
            "tables_queried": ["gaiadr4.gaia_source"],
        }
    except Exception as e_dr4:
        # Explicit fallback to gaiadr3 — never silent
        try:
            rows = cone_search(ra_deg, dec_deg, radius_arcsec=radius_arcsec, release="gaiadr3", timeout=timeout)
            release = "gaiadr3"
            fallback_used = True
            fallback_reason = f"gaiadr4 unavailable ({type(e_dr4).__name__}: {e_dr4})"
        except requests.exceptions.Timeout as e_t:
            return {
                "status": "timeout",
                "release": "gaiadr3",
                "fallback_used": True,
                "fallback_reason": f"gaiadr4 unavailable ({type(e_dr4).__name__})",
                "error": f"Timeout querying gaiadr3.gaia_source: {e_t}",
                "queried_utc": queried_utc,
                "tables_queried": ["gaiadr4.gaia_source", "gaiadr3.gaia_source"],
            }
        except Exception as e_dr3:
            return {
                "status": "error",
                "release": None,
                "fallback_used": True,
                "fallback_reason": f"gaiadr4: {type(e_dr4).__name__}; gaiadr3: {type(e_dr3).__name__}",
                "error": f"{type(e_dr3).__name__}: {e_dr3}",
                "queried_utc": queried_utc,
                "tables_queried": ["gaiadr4.gaia_source", "gaiadr3.gaia_source"],
            }

    if not rows:
        out = {
            "status": "unmatched",
            "release": release,
            "fallback_used": fallback_used,
            "fallback_reason": fallback_reason,
            "queried_utc": queried_utc,
            "tables_queried": [f"{release}.gaia_source"],
            "target": None,
            "neighbours_30arcsec": [],
            "nss": {},
        }
        if cache_path:
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            cache_path.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
        return out

    # Match expected Gaia source_id if present in cone, else nearest source within 3"
    target = None
    if expected_source_id is not None:
        esid = str(expected_source_id)
        target = next((r for r in rows if str(r.get("source_id")) == esid), None)
    if target is None and rows[0].get("sep_arcsec", 99.0) <= 3.0:
        target = rows[0]

    if target is None:
        out = {
            "status": "no_target_within_3arcsec",
            "release": release,
            "fallback_used": fallback_used,
            "fallback_reason": fallback_reason,
            "queried_utc": queried_utc,
            "tables_queried": [f"{release}.gaia_source"],
            "target": None,
            "neighbours_30arcsec": rows,
            "nss": {},
        }
        return out

    tg = target.get("phot_g_mean_mag")
    neighbours = []
    for r in rows:
        if str(r.get("source_id")) == str(target.get("source_id")):
            continue
        ng = r.get("phot_g_mean_mag")
        dg = round(ng - tg, 3) if (isinstance(ng, float) and isinstance(tg, float)) else None
        neighbours.append({
            "source_id": str(r.get("source_id")),
            "sep_arcsec": round(float(r["sep_arcsec"]), 3) if r.get("sep_arcsec") is not None else None,
            "phot_g_mean_mag": ng,
            "delta_g": dg,
            "parallax": r.get("parallax"),
            "pmra": r.get("pmra"),
            "pmdec": r.get("pmdec"),
            "ruwe": r.get("ruwe"),
        })

    nss = check_nss_companion(target["source_id"], release=release, timeout=timeout)
    tables_queried = [f"{release}.gaia_source", *nss["table_status"].keys()]
    has_nss_hit = any(len(v) > 0 for v in nss["records"].values())

    out = {
        "status": "ok",
        "release": release,
        "fallback_used": fallback_used,
        "fallback_reason": fallback_reason,
        "source_id": str(target["source_id"]),
        "queried_utc": queried_utc,
        "tables_queried": tables_queried,
        "target": {
            "source_id": str(target["source_id"]),
            "sep_arcsec": round(float(target["sep_arcsec"]), 3) if target.get("sep_arcsec") is not None else None,
            "parallax": target.get("parallax"),
            "parallax_error": target.get("parallax_error"),
            "pmra": target.get("pmra"),
            "pmdec": target.get("pmdec"),
            "phot_g_mean_mag": tg,
            "ruwe": target.get("ruwe"),
            "astrometric_excess_noise": target.get("astrometric_excess_noise"),
            "astrometric_excess_noise_sig": target.get("astrometric_excess_noise_sig"),
        },
        "neighbours_30arcsec": neighbours,
        "n_neighbours_30arcsec": len(neighbours),
        "nss_hit": has_nss_hit,
        "nss": nss["records"],
        "nss_table_status": nss["table_status"],
    }
    if cache_path:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    return out
