"""HOSTS-21 (HOSTS-17 part c): TESS observing intervals per sector on the Kepler timebase.

Source: the TESS Science Processing Center's orbit-time table (tess.mit.edu/public/files/TESS_orbit_times.csv),
kept as docs/reports/HOSTS-META/tess-orbit-times.csv and hashed. Each row is one orbit (or one half-orbit
segment from sector 56 on) with UTC start and end; the gaps between rows are the downlink gaps. These are
orbit intervals, an upper bound on usable data: momentum dumps and flagged cadences inside an orbit are not
removed here.

Time conversion: UTC -> TT by the fixed 69.184 s offset (TAI-UTC = 37 s since 2017; leap seconds before 2017
are irrelevant because the Kepler hosts' sectors start in 2019), TT taken as TDB (< 2 ms). The barycentric
light-time correction (up to +-0.0058 d) is not applied; it is far below the 0.5 d reference transit.
BTJD = JD - 2457000, BKJD = BJD - 2454833, so BKJD = BTJD + 2167.

Usage: python -m src.host_tess_intervals docs/reports/HOSTS-META/tess-orbit-times.csv \
           docs/reports/HOSTS-META/tess-sectors.json docs/reports/HOSTS-META/tess-intervals.json
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

SCHEMA = "coldworlds.host-tess-intervals.v1"
TT_MINUS_UTC_S = 69.184
JD_UNIX_EPOCH = 2440587.5
BTJD_ZERO, BKJD_ZERO = 2457000.0, 2454833.0


def utc_to_bkjd(stamp):
    t = dt.datetime.strptime(stamp.strip(), "%Y-%m-%d %H:%M:%S").replace(tzinfo=dt.timezone.utc)
    jd = JD_UNIX_EPOCH + (t.timestamp() + TT_MINUS_UTC_S) / 86400.0
    return round(jd - BKJD_ZERO, 6)


def read_orbits(text):
    """{sector: [(start_bkjd, end_bkjd), ...]} sorted, from the orbit CSV text (comment lines skipped)."""
    lines = [ln for ln in text.splitlines() if ln.strip() and not ln.startswith("#")]
    out = {}
    for row in csv.DictReader(lines):
        s = int(row["Sector"])
        a, b = utc_to_bkjd(row["Start of Orbit"]), utc_to_bkjd(row["End of Orbit"])
        if b <= a:
            raise ValueError(f"sector {s}: orbit ends before it starts")
        out.setdefault(s, []).append((a, b))
    for s, iv in out.items():
        iv.sort()
        if any(iv[i][1] > iv[i + 1][0] for i in range(len(iv) - 1)):
            raise ValueError(f"sector {s}: overlapping orbit intervals")
    return out


def host_intervals(sector_rows, orbits):
    """Intervals for one host from its sector list. None stays None (unknown coverage).

    A sector missing from the orbit table is an error, never silently dropped."""
    if sector_rows is None:
        return None
    out = []
    for e in sector_rows:
        if e["sector"] not in orbits:
            raise KeyError(f"sector {e['sector']} not in the orbit table")
        out.extend({"sector": e["sector"], "start_bkjd": a, "end_bkjd": b} for a, b in orbits[e["sector"]])
    return out


def build(orbit_text, sectors_table):
    orbits = read_orbits(orbit_text)
    rows, total = [], 0.0
    for r in sectors_table["rows"]:
        iv = host_intervals(r["sectors"], orbits)
        days = None if iv is None else round(sum(x["end_bkjd"] - x["start_bkjd"] for x in iv), 6)
        total += days or 0.0
        rows.append({"kic": r["kic"], "n_intervals": None if iv is None else len(iv), "orbit_days": days})
    known = [r["orbit_days"] for r in rows if r["orbit_days"] is not None]
    return {
        "schema": SCHEMA,
        "orbit_table_sha256": hashlib.sha256(orbit_text.encode()).hexdigest(),
        "orbit_table_last_sector": max(orbits),
        "conversion": "UTC + 69.184 s = TT ~ TDB; no barycentric correction (<= 0.0058 d); BKJD = BTJD + 2167",
        "scope": "orbit intervals (upper bound on usable data); in-orbit flagged cadences not removed. Per-host intervals "
                 "are host_intervals(tess-sectors row, sectors) and are not repeated here.",
        "counts": {"hosts": len(rows), "unknown": len(rows) - len(known),
                   "median_orbit_days": sorted(known)[len(known) // 2] if known else None},
        "sectors": {str(s): [list(x) for x in orbits[s]] for s in sorted(orbits)},
        "rows": rows,
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("orbits")
    ap.add_argument("sectors")
    ap.add_argument("out")
    a = ap.parse_args(argv)
    sectors_bytes = Path(a.sectors).read_bytes()
    table = build(Path(a.orbits).read_text(), json.loads(sectors_bytes))
    table["sectors_table_sha256"] = hashlib.sha256(sectors_bytes).hexdigest()
    Path(a.out).write_text(json.dumps(table, indent=1, sort_keys=True) + "\n")
    print(json.dumps(table["counts"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
