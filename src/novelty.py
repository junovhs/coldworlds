"""R8 novelty matcher (GATE-04; DEC-17, Science Q2): is a passing peak already catalogued?

Each data-bearing transit epoch of the peak is checked against every catalogued signal on the same star.
An epoch matches an entry when it lies within one catalogued duration (at least MIN_TOL_DAYS) of one of that
entry's predicted transits (single-transit entries: of its one epoch). Matching epochs, not periods, also
catches aliases: a peak at twice a known period lands every event on a known transit.

  known    >= half of the peak's events (and at least one) match one entry
  partial  some events match an entry, fewer than half
  new      no event matches anything

Catalogues are frozen to controls/novelty/catalog.json (rows + query + SHA-256) by `fetch`, so the match is
reproducible offline. Sources now: cumulative KOI (all dispositions) and DR25 TCEs from the NASA Exoplanet
Archive. The Villanova EB catalogue and published single-transit lists are a follow-up (VizieR and the
Villanova site were unreachable from Homebox on 2026-12-11).
Usage: python -m src.novelty fetch controls/novelty/catalog.json
"""
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

MIN_TOL_DAYS = 0.25
TAP = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"
QUERIES = {
    "koi": "select kepid,kepoi_name,koi_disposition,koi_period,koi_time0bk,koi_duration from cumulative",
    "tce": "select kepid,tce_plnt_num,tce_period,tce_time0bk,tce_duration from q1_q17_dr25_tce",
}


def normalise(source, r):
    """One catalogue row as {kepid, source, name, period (None = single), t0 (BKJD), duration_days}."""
    if source == "koi":
        name, p, t0, dh = r["kepoi_name"], r["koi_period"], r["koi_time0bk"], r["koi_duration"]
        name = f"{name} ({r['koi_disposition']})"
    elif source == "tce":
        name, p, t0, dh = f"TCE {r['kepid']}-{r['tce_plnt_num']:02d}", r["tce_period"], r["tce_time0bk"], r["tce_duration"]
    else:                                           # single-transit lists: period None, duration in hours
        name, p, t0, dh = r["name"], r.get("period"), r["t0"], r["duration_hours"]
    if t0 is None or dh is None:
        return None
    return {"kepid": int(r["kepid"]), "source": source, "name": name,
            "period": float(p) if p not in (None, 0) else None, "t0": float(t0), "duration_days": float(dh) / 24}


def index(rows):
    idx = defaultdict(list)
    for r in rows:
        idx[r["kepid"]].append(r)
    return idx


def epoch_hit(t, entry):
    tol = max(entry["duration_days"], MIN_TOL_DAYS)
    if entry["period"] is None:
        return abs(t - entry["t0"]) <= tol
    c = (t - entry["t0"]) / entry["period"]
    return abs(c - round(c)) * entry["period"] <= tol


def match(kic, epochs, idx):
    """Classify one peak from its data-bearing epochs (BKJD, original detector time)."""
    best, hits_any = None, False
    for e in idx.get(int(kic), []):
        k = sum(epoch_hit(t, e) for t in epochs)
        hits_any |= k > 0
        if k and (best is None or k > best[0]):
            best = (k, e)
    if best and best[0] * 2 >= len(epochs):
        status = "known"
    elif hits_any:
        status = "partial"
    else:
        status = "new"
    return {"status": status, "matched_events": best[0] if best else 0, "n_events": len(epochs),
            "entry": {k: best[1][k] for k in ("source", "name", "period", "t0")} if best else None}


def peak_epochs(receipt, peak):
    from src.vetting_v1 import events, to_original_times
    return to_original_times(receipt, events(peak))


def load(path):
    doc = json.loads(Path(path).read_text())
    body = json.dumps(doc["rows"], sort_keys=True).encode()
    if hashlib.sha256(body).hexdigest() != doc["rows_sha256"]:
        raise ValueError(f"{path}: catalogue rows do not match their recorded digest")
    return index(doc["rows"])


def fetch(out):
    import datetime
    import requests
    rows = []
    for source, q in QUERIES.items():
        resp = requests.get(TAP, params={"query": q, "format": "json"}, timeout=300)
        resp.raise_for_status()
        rows += [n for n in (normalise(source, r) for r in resp.json()) if n]
    rows.sort(key=lambda r: (r["kepid"], r["source"], r["name"]))
    doc = {"fetched_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "endpoint": TAP, "queries": QUERIES, "n_rows": len(rows),
           "rows_sha256": hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest(), "rows": rows}
    Path(out).write_text(json.dumps(doc, separators=(",", ":")) + "\n")
    return doc


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        d = fetch(sys.argv[2])
        print(d["n_rows"], d["rows_sha256"])
