"""Build the Phase 1 Kepler shard star lists from the DR25 stellar table.

Deterministic: eligible KIC IDs are ordered by SHA-256(seed:kepid) and sliced
into shards, so anyone can rebuild the same lists from the same archive rows.
Shard files hold IDs only (same blind format as the control search manifest).
"""
import argparse
import hashlib
import json
from pathlib import Path

import requests

TAP = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"
QUERY = ("select kepid from keplerstellar where st_delivname = 'q1_q17_dr25_stellar' "
         "and teff between 4000 and 6500 and logg >= 4.0 and kepmag <= 15 and dataspan >= 1000")
SEED = "coldworlds-p1-kepler-v1"


def eligible():
    r = requests.get(TAP, params={"query": QUERY, "format": "json"}, timeout=120)
    r.raise_for_status()
    return sorted({int(row["kepid"]) for row in r.json()})


def build(ids, n_shards, size, exclude=()):
    ids = [i for i in ids if i not in set(exclude)]
    ids.sort(key=lambda k: hashlib.sha256(f"{SEED}:{k}".encode()).hexdigest())
    return [ids[s * size:(s + 1) * size] for s in range(n_shards)]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=Path("shards"))
    ap.add_argument("--shards", type=int, default=4)
    ap.add_argument("--size", type=int, default=2500)
    ap.add_argument("--exclude", type=Path, default=Path("docs/reports/PIPE-01/blind-search-inputs.json"),
                    help="ID manifest whose Kepler hosts are held out (the control bench)")
    a = ap.parse_args()
    held_out = [t["archive_id"] for t in json.loads(a.exclude.read_text())["targets"] if t["mission"] == "Kepler"]
    ids = eligible()
    for n, chunk in enumerate(build(ids, a.shards, a.size, held_out), 1):
        path = a.out / f"P1-KEP-{n:02d}.json"
        path.write_text(json.dumps({"shard": f"P1-KEP-{n:02d}", "seed": SEED, "query": QUERY,
                                    "eligible": len(ids), "held_out_control_hosts": held_out,
                                    "targets": [{"mission": "Kepler", "archive_id": k} for k in chunk]}, indent=0))
        print(path, len(chunk), hashlib.sha256(path.read_bytes()).hexdigest())
