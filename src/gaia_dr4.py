"""Live ESA Gaia DR4 TAP astrometry & companion-mass client."""

from __future__ import annotations

import csv
import io
from typing import Any

import requests

GAIA_TAP_URL = "https://gea.esac.esa.int/tap-server/tap/sync"
USER_AGENT = "ColdWorlds/0.1 (https://github.com/junovhs/coldworlds)"


def query_adql(adql: str, timeout: int = 30) -> list[dict[str, str]]:
    """Execute a synchronous ADQL query against the live ESA Gaia TAP server."""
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
    resp.raise_for_status()
    reader = csv.DictReader(io.StringIO(resp.text))
    return list(reader)


def cone_search_dr4(ra_deg: float, dec_deg: float, radius_arcsec: float = 3.0) -> list[dict[str, Any]]:
    """Query gaiadr4.gaia_source around (ra_deg, dec_deg), ordered by angular separation."""
    radius_deg = radius_arcsec / 3600.0
    adql = (
        "SELECT TOP 5 source_id, ra, dec, parallax, parallax_error, pmra, pmdec, "
        "phot_g_mean_mag, ruwe, "
        f"DISTANCE(POINT('ICRS', ra, dec), POINT('ICRS', {ra_deg:.7f}, {dec_deg:.7f})) * 3600.0 AS sep_arcsec "
        "FROM gaiadr4.gaia_source "
        f"WHERE 1=CONTAINS(POINT('ICRS', ra, dec), CIRCLE('ICRS', {ra_deg:.7f}, {dec_deg:.7f}, {radius_deg:.7f})) "
        "ORDER BY sep_arcsec ASC"
    )
    rows = query_adql(adql)
    for r in rows:
        for k in ("ra", "dec", "parallax", "parallax_error", "pmra", "pmdec", "phot_g_mean_mag", "ruwe", "sep_arcsec"):
            if r.get(k) not in (None, ""):
                try:
                    r[k] = float(r[k])
                except ValueError:
                    pass
    return rows


def check_nss_companion(source_id: int | str) -> dict[str, list[dict[str, str]]]:
    """Check Gaia DR4 non-single-star orbit, acceleration, and companion-mass tables."""
    sid = int(source_id)
    out: dict[str, list[dict[str, str]]] = {}
    for tbl in ("gaiadr4.nss_two_body_orbit", "gaiadr4.nss_acceleration_astro", "gaiadr4.nss_masses"):
        adql = f"SELECT TOP 5 * FROM {tbl} WHERE source_id = {sid}"
        try:
            out[tbl] = query_adql(adql)
        except Exception:
            out[tbl] = []
    return out
