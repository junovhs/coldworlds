"""VET-15: vetting stage 3, implied companion size from the host's catalogued radius (R5).

Eclipsing binaries with no visible secondary and a flat-bottomed primary (K00044.01, K00259.01, K00145.01 on
the CAL-V tune side) pass VET-14. What gives them away is size. From the search receipt alone (no light curve):

  k            = sqrt(TLS depth)                     radius ratio (limb darkening makes this a slight overestimate
                                                       for a central transit, so the ceiling stays conservative)
  rp_rjup      = k x R*                               implied companion radius, Jupiter radii
  rp_rjup_lo   = k x (R* - 1 sigma)                   the same with the host at its lower 1-sigma radius
  dur_ratio    = TLS duration / central duration       central duration of a circular orbit with impact 0 around a
                                                       star of catalogued R* and M*: (P/pi) asin((1+k) R*/a)

Veto: rp_rjup_lo > SIZE_CEILING_RJUP. The ceiling is a physical bound, not a tuned threshold: no known
planet or brown dwarf is larger than 2 R_Jup, and at P > 30 d the largest known giants are about 1.3 R_Jup.
It does not use one of VET-06's 5 thresholds. dur_ratio is reported only (eccentric orbits and wrong stellar
classes both move it); if it is ever used to veto, it is one of the 5.

Stellar table: controls/stellar/dr25-stellar.csv.gz (Kepler DR25, frozen; see its manifest).

  python -m src.vetting_size tune RUN KOI_CSV OUT_JSON [--side tune]
"""
import argparse
import csv
import gzip
import json
import math
from pathlib import Path

STELLAR = Path(__file__).resolve().parent.parent / "controls" / "stellar" / "dr25-stellar.csv.gz"
SIZE_CEILING_RJUP = 2.0
RJUP_RSUN = 0.10045
AU_RSUN = 215.032


def _f(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def load_stellar(path=STELLAR):
    out = {}
    with gzip.open(path, "rt") as fh:
        for r in csv.DictReader(fh):
            out[int(r["kepid"])] = {"radius": _f(r["radius"]), "radius_err2": _f(r["radius_err2"]),
                                    "mass": _f(r["mass"]), "logg": _f(r["logg"]), "teff": _f(r["teff"])}
    return out


def size(period_days, duration_days, depth_frac, star):
    """depth_frac: fractional transit depth (1 - TLS 'depth' flux level). star: one load_stellar row or None."""
    out = {"rp_rjup": None, "rp_rjup_lo": None, "dur_ratio": None, "size_veto": None, "rstar": None}
    if not star or not star.get("radius") or depth_frac is None or depth_frac <= 0:
        return out
    k = math.sqrt(depth_frac)
    r = star["radius"]
    r_lo = r + star["radius_err2"] if star.get("radius_err2") is not None else r
    r_lo = max(r_lo, 0.5 * r)
    out["rstar"] = r
    out["rp_rjup"] = k * r / RJUP_RSUN
    out["rp_rjup_lo"] = k * r_lo / RJUP_RSUN
    out["size_veto"] = bool(out["rp_rjup_lo"] > SIZE_CEILING_RJUP)
    m = star.get("mass")
    if m and m > 0 and duration_days:
        a = AU_RSUN * (m * (period_days / 365.25) ** 2) ** (1 / 3)
        x = min(1.0, (1 + k) * r / a)
        t0 = period_days / math.pi * math.asin(x)
        out["dur_ratio"] = duration_days / t0 if t0 > 0 else None
    return out


def for_peak(kic, peak, stellar):
    depth = 1.0 - peak["depth"] if peak.get("depth") is not None else None
    return size(peak["period_days"], peak.get("duration_days"), depth, stellar.get(int(kic)))


def run_tune(run, koi_csv, out, which):
    from src.vetting_tune import collect
    stellar = load_stellar()
    res = []
    for r in collect(run, koi_csv):
        if r["side"] != which:
            continue
        rec = json.loads(Path(run, r["kind"], f"{r['kic']}.json").read_text())
        peak, = [p for p in rec["periodic"]["peaks"] if p["iteration"] == r["pass_number"] - 1]
        row = {k: r.get(k) for k in ("label", "kind", "kic", "pass_number", "period_days", "sde", "ref", "side")}
        row.update(for_peak(r["kic"], peak, stellar))
        res.append(row)
    summary = {}
    for lab in sorted({x["label"] for x in res}):
        rows = [x for x in res if x["label"] == lab]
        summary[lab] = {"peaks": len(rows), "vetoed": sum(bool(x["size_veto"]) for x in rows),
                        "no_radius": sum(x["size_veto"] is None for x in rows),
                        "vetoed_refs": sorted({str(x["ref"]) for x in rows if x["size_veto"] and x["ref"]})}
    Path(out).write_text(json.dumps({"side": which, "ceiling_rjup": SIZE_CEILING_RJUP,
                                     "stellar_table": str(STELLAR.relative_to(STELLAR.parents[2])),
                                     "summary": summary, "rows": res}, indent=1) + "\n")
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["tune"])
    ap.add_argument("run")
    ap.add_argument("koi_csv")
    ap.add_argument("out")
    ap.add_argument("--side", default="tune")
    a = ap.parse_args()
    print(json.dumps(run_tune(a.run, a.koi_csv, a.out, a.side), indent=1))
