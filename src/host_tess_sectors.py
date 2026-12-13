"""HOSTS-20 (HOSTS-17 part b): archived TESS sectors that put each roster host on a detector.

Source: MAST's TESSCut sector service (`/tesscut/api/v0.1/sector?ra=&dec=&radius=0m`), queried at the TIC v8.2
position from HOSTS-19 (`tic-match.json`). It lists the archived full-frame-image sectors, with camera and CCD,
whose footprint contains the position. One entry per sector, so a sector's SPOC 2-minute and FFI products can
never be counted twice (2-minute targets are a subset of FFI coverage). Scheduled future sectors are not in this
source; they are recorded as not fetched, never as absent.

Unknown stays unknown: a host whose query fails after retries gets `sectors: null`; an empty list from a
successful (HTTP 200, parseable) answer is a verified zero. Every raw response body is kept in a JSON-lines file
with its SHA-256, so the table rebuilds offline (`--from-raw`) without MAST.

Usage:
  python -m src.host_tess_sectors docs/reports/HOSTS-META/tic-match.json docs/reports/HOSTS-META/tess-sectors.json
  python -m src.host_tess_sectors TIC OUT --from-raw     # rebuild from OUT's raw file only
"""
import argparse
import hashlib
import json
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SCHEMA = "coldworlds.host-tess-sectors.v1"
URL = "https://mast.stsci.edu/tesscut/api/v0.1/sector"
WORKERS = 8
RETRIES = 4


def query_url(ra, dec):
    return URL + "?" + urllib.parse.urlencode({"ra": repr(float(ra)), "dec": repr(float(dec)), "radius": "0m"})


def fetch_one(kic, ra, dec, retries=RETRIES, timeout=60):
    """Raw record for one host: {kic, url, http, body, sha256, error}. Never raises."""
    url = query_url(ra, dec)
    err = None
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as r:
                body = r.read().decode()
                return {"kic": int(kic), "url": url, "http": r.status, "body": body,
                        "sha256": hashlib.sha256(body.encode()).hexdigest(), "error": None}
        except Exception as e:  # transient MAST errors: back off and retry, then record as unknown
            err = f"{type(e).__name__}: {e}"
            time.sleep(2 * (attempt + 1))
    return {"kic": int(kic), "url": url, "http": None, "body": None, "sha256": None, "error": err}


def parse(raw):
    """Sorted, de-duplicated sector list from one raw record, or None when coverage is unknown."""
    if raw.get("error") or raw.get("http") != 200 or raw.get("body") is None:
        return None
    if hashlib.sha256(raw["body"].encode()).hexdigest() != raw["sha256"]:
        raise ValueError(f"KIC {raw['kic']}: raw body does not match its SHA-256")
    try:
        results = json.loads(raw["body"])["results"]
    except (ValueError, KeyError, TypeError):
        return None
    by_sector = {}
    for r in results:
        s = int(r["sector"])
        entry = {"sector": s, "camera": int(r["camera"]), "ccd": int(r["ccd"])}
        if s in by_sector and by_sector[s] != entry:
            # one position on two CCDs in one sector is impossible; refuse rather than guess
            raise ValueError(f"KIC {raw['kic']}: sector {s} listed on two detectors")
        by_sector[s] = entry
    return [by_sector[s] for s in sorted(by_sector)]


def build(roster, raws, tic_sha):
    """roster: {kic: (ra, dec)}; raws: {kic: raw record}. Deterministic table (no clock)."""
    rows, unknown = [], []
    for kic in sorted(roster, key=int):
        raw = raws.get(int(kic))
        sectors = parse(raw) if raw else None
        if sectors is None:
            unknown.append(int(kic))
        rows.append({"kic": int(kic), "ra": roster[kic][0], "dec": roster[kic][1],
                     "sectors": sectors, "n_sectors": None if sectors is None else len(sectors),
                     "raw_sha256": raw.get("sha256") if raw else None})
    known = [r for r in rows if r["sectors"] is not None]
    all_sectors = sorted({s["sector"] for r in known for s in r["sectors"]})
    n = [r["n_sectors"] for r in known]
    return {
        "schema": SCHEMA,
        "source": URL + " (radius=0m, TIC v8.2 position from tic-match.json)",
        "tic_match_sha256": tic_sha,
        "scope": "archived FFI sectors only; scheduled future sectors not fetched (not recorded as absent)",
        "counts": {"hosts": len(rows), "known": len(known), "unknown": len(unknown),
                   "verified_zero": sum(1 for x in n if x == 0),
                   "median_sectors": (sorted(n)[len(n) // 2] if n else None),
                   "max_sector_seen": all_sectors[-1] if all_sectors else None},
        "unknown": unknown,
        "rows": rows,
    }


def roster_from_tic(tic):
    out = {}
    for kic, h in tic["hosts"].items():
        if h.get("status") == "matched" and h.get("ra") is not None and h.get("dec") is not None:
            out[int(kic)] = (h["ra"], h["dec"])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("tic")
    ap.add_argument("out")
    ap.add_argument("--from-raw", action="store_true")
    ap.add_argument("--workers", type=int, default=WORKERS)
    a = ap.parse_args(argv)
    tic_bytes = Path(a.tic).read_bytes()
    tic = json.loads(tic_bytes)
    roster = roster_from_tic(tic)
    if len(roster) != len(tic["hosts"]):
        print(f"warning: {len(tic['hosts']) - len(roster)} hosts lack a matched TIC position", file=sys.stderr)
    out = Path(a.out)
    raw_path = out.with_name(out.stem + "-raw.jsonl")
    if a.from_raw:
        raws = {r["kic"]: r for r in map(json.loads, raw_path.read_text().splitlines())}
    else:
        with ThreadPoolExecutor(a.workers) as ex:
            got = list(ex.map(lambda k: fetch_one(k, *roster[k]), sorted(roster)))
        raws = {r["kic"]: r for r in got}
        raw_path.write_text("".join(json.dumps(raws[k], sort_keys=True) + "\n" for k in sorted(raws)))
    table = build(roster, raws, hashlib.sha256(tic_bytes).hexdigest())
    table["raw_file"] = raw_path.name
    table["raw_file_sha256"] = hashlib.sha256(raw_path.read_bytes()).hexdigest()
    out.write_text(json.dumps(table, indent=1, sort_keys=True) + "\n")
    print(json.dumps(table["counts"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
