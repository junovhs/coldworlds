"""Resolve frozen control rows to archive IDs without exporting ephemerides."""

import argparse
import hashlib
import json
import re
from pathlib import Path

from astropy.coordinates import SkyCoord
from astropy import units as u
import requests

TAP = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"


def tap(query):
    resp = requests.get(TAP, params={"query": query, "format": "json"}, timeout=20)
    resp.raise_for_status()
    return resp.json()


def resolve_target(row):
    if row["disc_facility"] == "Kepler":
        ra, dec = float(row["ra"]), float(row["dec"])
        rows = tap(
            "select distinct kepid, ra, dec from cumulative "
            f"where ra between {ra-0.01:.8f} and {ra+0.01:.8f} "
            f"and dec between {dec-0.01:.8f} and {dec+0.01:.8f}"
        )
        origin = SkyCoord(ra*u.deg, dec*u.deg)
        ids = {
            int(r["kepid"]) for r in rows
            if origin.separation(SkyCoord(r["ra"]*u.deg, r["dec"]*u.deg)).arcsec <= 2
        }
        mission = "Kepler"
    else:
        host = row["hostname"].replace("'", "''")
        rows = tap(f"select distinct tic_id from pscomppars where hostname = '{host}'")
        ids = set()
        for r in rows:
            match = re.fullmatch(r"TIC\s+(\d+)", r["tic_id"] or "")
            if match:
                ids.add(int(match[1]))
        mission = "TESS"
    if len(ids) != 1:
        raise ValueError(f"{mission} host {row['hostname']} has {len(ids)} unambiguous archive matches")
    return mission, ids.pop()


def resolve(benchmark):
    data = benchmark.read_bytes()
    groups = {}
    cache = {}
    for index, row in enumerate(json.loads(data)["controls"]):
        identity = (row["disc_facility"], row["hostname"])
        if identity not in cache:
            cache[identity] = resolve_target(row)
        groups.setdefault(cache[identity], []).append(index)
    return {
        "benchmark_sha256": hashlib.sha256(data).hexdigest(),
        "targets": [
            {"mission": mission, "archive_id": target, "control_rows": indices}
            for (mission, target), indices in sorted(groups.items())
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("benchmark", type=Path)
    print(json.dumps(resolve(parser.parse_args().benchmark), indent=2))
