"""Build and freeze the 20-star known long-period cold-planet control bench."""

from __future__ import annotations

import csv
import hashlib
import io
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

from src.gaia_dr4 import cone_search_dr4

NEA_TAP_URL = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"


def fetch_nea_controls() -> list[dict[str, Any]]:
    """Fetch 10 Kepler (P > 100 d, incl. Kepler-421 b) + 10 TESS (P > 50 d) confirmed transiting planets."""
    kepler_q = (
        "SELECT TOP 10 pl_name, hostname, disc_facility, pl_orbper, pl_rade, pl_tranmid, pl_trandur, ra, dec, sy_tmag "
        "FROM pscomppars "
        "WHERE tran_flag = 1 AND disc_facility = 'Kepler' AND pl_orbper >= 100 AND pl_rade >= 2.5 "
        "AND pl_tranmid IS NOT NULL AND pl_trandur IS NOT NULL "
        "ORDER BY CASE WHEN pl_name = 'Kepler-421 b' THEN 0 ELSE 1 END, pl_orbper DESC"
    )
    tess_q = (
        "SELECT TOP 10 pl_name, hostname, disc_facility, pl_orbper, pl_rade, pl_tranmid, pl_trandur, ra, dec, sy_tmag "
        "FROM pscomppars "
        "WHERE tran_flag = 1 AND disc_facility LIKE '%TESS%' AND pl_orbper >= 50 AND pl_rade >= 3.0 "
        "AND pl_tranmid IS NOT NULL AND pl_trandur IS NOT NULL "
        "ORDER BY pl_orbper DESC"
    )
    controls: list[dict[str, Any]] = []
    for query in (kepler_q, tess_q):
        resp = requests.get(NEA_TAP_URL, params={"query": query, "format": "csv"}, timeout=30)
        resp.raise_for_status()
        for row in csv.DictReader(io.StringIO(resp.text)):
            entry: dict[str, Any] = {
                "pl_name": row["pl_name"],
                "hostname": row["hostname"],
                "disc_facility": row["disc_facility"],
                "pl_orbper_days": round(float(row["pl_orbper"]), 6),
                "pl_rade_rearth": round(float(row["pl_rade"]), 3),
                "pl_tranmid_bjd": round(float(row["pl_tranmid"]), 6),
                "pl_trandur_hr": round(float(row["pl_trandur"]), 3),
                "ra": round(float(row["ra"]), 6),
                "dec": round(float(row["dec"]), 6),
                "tmag": round(float(row["sy_tmag"]), 3) if row.get("sy_tmag") else None,
            }
            # Attach live Gaia DR4 source match
            matches = cone_search_dr4(entry["ra"], entry["dec"], radius_arcsec=3.0)
            if matches:
                top = matches[0]
                entry["gaia_dr4_source_id"] = top["source_id"]
                entry["gaia_dr4_sep_arcsec"] = round(float(top["sep_arcsec"]), 4)
                entry["gaia_dr4_ruwe"] = round(float(top["ruwe"]), 4) if isinstance(top.get("ruwe"), float) else None
            else:
                entry["gaia_dr4_source_id"] = None
            controls.append(entry)
    return controls


def solve_duotransit_aliases(
    t1: float,
    t2: float,
    min_period: float = 20.0,
    observed_windows: list[tuple[float, float]] | None = None,
    margin_days: float = 0.25,
) -> list[dict[str, Any]]:
    """Compute allowed discrete orbital period aliases P_k = (t2 - t1) / k and prune aliases hit by observed gaps."""
    dt = abs(t2 - t1)
    if dt <= 0 or min_period <= 0:
        return []
    t_start = min(t1, t2)
    k_max = int(dt // min_period)
    aliases: list[dict[str, Any]] = []
    for k in range(1, k_max + 1):
        p = dt / k
        ruled_out = False
        if observed_windows and k > 1:
            for j in range(1, k):
                t_mid = t_start + j * p
                for w0, w1 in observed_windows:
                    if (w0 + margin_days) <= t_mid <= (w1 - margin_days):
                        ruled_out = True
                        break
                if ruled_out:
                    break
        aliases.append({"k": k, "period_days": round(p, 6), "ruled_out_by_window": ruled_out})
    return aliases


def main() -> None:
    controls = fetch_nea_controls()
    payload = {
        "version": 1,
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "NASA Exoplanet Archive (pscomppars) + ESA Gaia DR4 (gaiadr4.gaia_source)",
        "count": len(controls),
        "controls": controls,
    }
    raw = json.dumps(payload, indent=2, sort_keys=False)
    payload["content_sha256"] = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    out_path = Path("controls/benchmark_v1.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(controls)} controls to {out_path} (sha256={payload['content_sha256'][:16]}...)")


if __name__ == "__main__":
    main()
