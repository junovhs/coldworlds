"""HOSTS-19: match each roster host's KIC to its TIC v8.2 entry (Tmag, contamination ratio, position).

Queried from MAST's TIC by the TIC's own KIC column (astroquery, already in the pipeline venv). Rows whose
disposition is DUPLICATE or ARTIFACT are kept in the record but never chosen. SPLIT rows (a 2MASS source
resolved into several Gaia stars, a real star in TIC v8) are chosen but flagged, because their photometry and
contamination may describe a blend. A KIC with no clean row is
"unmatched", with more than one clean row "ambiguous"; neither is guessed. Raw rows are kept and hashed so the
choice can be re-derived without MAST.

Usage: python -m src.host_tic shards/P1-HOSTS-targets.json docs/reports/HOSTS-META/tic-match.json
"""
import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

SCHEMA = "coldworlds.host-tic.v1"
FIELDS = ("ID", "KIC", "Tmag", "e_Tmag", "contratio", "ra", "dec", "Teff", "rad", "disposition", "duplicate_id",
          "objType", "GAIA")
REJECT = {"DUPLICATE", "ARTIFACT"}
FLAG = {"SPLIT"}
CHUNK = 300


def _clean(v):
    if v is None:
        return None
    try:
        if hasattr(v, "mask") and bool(v.mask):
            return None
    except (TypeError, ValueError):
        pass
    if hasattr(v, "item"):
        v = v.item()
    if isinstance(v, bytes):
        v = v.decode()
    if isinstance(v, float) and not math.isfinite(v):
        return None
    if isinstance(v, str):
        v = v.strip()
        return v or None
    return v


def fetch_rows(kics, chunk=CHUNK, retries=3):
    """All TIC rows whose KIC is in kics, as plain dicts with FIELDS."""
    from astroquery.mast import Catalogs
    rows = []
    for i in range(0, len(kics), chunk):
        part = kics[i:i + chunk]
        for attempt in range(retries):
            try:
                t = Catalogs.query_criteria(catalog="Tic", KIC=[int(k) for k in part])
                break
            except Exception:  # transient MAST errors: retry, then fail loudly
                if attempt == retries - 1:
                    raise
                time.sleep(10 * (attempt + 1))
        for r in t:
            rows.append({f: _clean(r[f]) if f in t.colnames else None for f in FIELDS})
    return rows


def choose(kics, rows):
    """Map each KIC to {status, tic, ...}. Pure function of the rows."""
    by = {}
    for r in rows:
        if r.get("KIC") is not None:
            by.setdefault(int(r["KIC"]), []).append(r)
    out = {}
    for k in kics:
        cand = sorted(by.get(int(k), []), key=lambda r: int(r["ID"]))
        clean = [r for r in cand if (r.get("disposition") or "").upper() not in REJECT]
        entry = {"status": "matched" if len(clean) == 1 else ("unmatched" if not clean else "ambiguous"),
                 "n_rows": len(cand), "rejected": [int(r["ID"]) for r in cand if r not in clean]}
        if len(clean) == 1:
            r = clean[0]
            entry.update(tic=int(r["ID"]), tmag=r["Tmag"], e_tmag=r["e_Tmag"], contratio=r["contratio"],
                         ra=r["ra"], dec=r["dec"], gaia=r["GAIA"], disposition=r.get("disposition"),
                         flagged=(r.get("disposition") or "").upper() in FLAG)
        elif clean:
            entry["candidates"] = [int(r["ID"]) for r in clean]
        out[str(int(k))] = entry
    return out


def build(roster_path, rows=None):
    roster = [int(k) for k in json.loads(Path(roster_path).read_text())["host_ids"]]
    if rows is None:
        rows = fetch_rows(roster)
    rows = sorted(rows, key=lambda r: (int(r["KIC"] or 0), int(r["ID"])))
    raw = json.dumps(rows, sort_keys=True, separators=(",", ":"))
    hosts = choose(roster, rows)
    counts = {s: sum(1 for h in hosts.values() if h["status"] == s) for s in ("matched", "unmatched", "ambiguous")}
    counts["flagged"] = sum(1 for h in hosts.values() if h.get("flagged"))
    missing_contam = sum(1 for h in hosts.values() if h["status"] == "matched" and h["contratio"] is None)
    return {"schema": SCHEMA, "source": "MAST TIC v8.2 via astroquery Catalogs.query_criteria(catalog='Tic', KIC=...)",
            "roster": str(roster_path), "roster_sha256": hashlib.sha256(Path(roster_path).read_bytes()).hexdigest(),
            "rows_sha256": hashlib.sha256(raw.encode()).hexdigest(), "n_roster": len(roster), "counts": counts,
            "matched_without_contratio": missing_contam, "hosts": hosts, "raw_rows": rows}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("roster")
    ap.add_argument("out")
    ap.add_argument("--from-raw", help="rebuild from an earlier output's raw_rows instead of querying MAST")
    a = ap.parse_args(argv)
    if a.from_raw:
        old = json.loads(Path(a.from_raw).read_text())
        body = build(a.roster, rows=old["raw_rows"])
        body["fetched_utc"] = old["fetched_utc"]
    else:
        body = build(a.roster)
        body["fetched_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    Path(a.out).write_text(json.dumps(body, indent=1, sort_keys=True) + "\n")
    print(json.dumps({k: body[k] for k in ("n_roster", "counts", "matched_without_contratio", "rows_sha256")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
