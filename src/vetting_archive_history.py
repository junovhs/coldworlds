"""Annotate Kepler vetting inputs using DR25 TCEs; this is not a veto."""
import argparse
import json
from math import isfinite
from pathlib import Path

from src.blind_score import TIME_ZERO_BJD, orbit_match
from src.control_targets import TAP, tap
from src.vetting_cal import sha, verified_inputs

TABLE = "q1_q17_dr25_tce"


def compare(kic, peak, rows):
    direct, near = [], []
    for row in rows:
        if int(row["kepid"]) != kic:
            raise ValueError("Archive row belongs to another target")
        if any(row.get(f) is None for f in ("tce_period", "tce_time0bk", "tce_duration")):
            continue
        period, epoch, duration = (float(row[f]) for f in ("tce_period", "tce_time0bk", "tce_duration"))
        if not all(isfinite(x) for x in (period, epoch, duration)) or min(period, duration) <= 0:
            continue
        match = orbit_match(peak, epoch + TIME_ZERO_BJD["bkjd"], period, duration, "bkjd")
        if match["orbit_match"]:
            direct.append(dict(row, **match))
        elif match["relative_period_error"] <= .01:
            near.append(dict(row, **match))
    return {"ephemeris_matches": direct, "period_only_matches": near}


def check(initial, pool, seal, bundle):
    stage = json.loads(initial)
    if stage["input_pool_sha256"] != sha(pool) or stage["bundle_sha256"] != sha(bundle):
        raise ValueError("Initial screen does not come from this sealed pool")
    records, expected = verified_inputs(json.loads(pool), json.loads(seal), bundle)
    recs = {}
    for blob in records:
        rec = json.loads(blob)
        if rec["mission"] != "Kepler" or rec["time_format"] != "bkjd":
            raise ValueError("Incompatible mission or time scale")
        recs[rec["archive_id"]] = rec
    all_rows = stage["screens"]
    if len(all_rows) != len(expected) or {
        (r["kic"], r["iteration"]): (r["period_days"], r["input_sha256"]) for r in all_rows
    } != expected:
        raise ValueError("Initial peak rows differ from the sealed pool")
    pending = [r for r in all_rows if r["outcome"] == "unvetted"]
    ids = sorted({r["kic"] for r in pending})
    result = {"input_initial_screen_sha256": sha(initial), "tap": TAP, "table": TABLE,
              "tested_stars": ids, "annotations": []}
    if not ids:
        return result
    query = (f"select kepid,tce_plnt_num,tce_period,tce_time0bk,tce_duration,tce_max_mult_ev "
             f"from {TABLE} where kepid in (" + ",".join(map(str, ids)) + ")")
    rows = tap(query)
    if not isinstance(rows, list) or any(int(r["kepid"]) not in ids for r in rows):
        raise ValueError("Unexpected archive response")
    result.update(query=query, archive_rows=rows)
    for r in pending:
        k = r["kic"]
        pk, = [p for p in recs[k]["periodic"]["peaks"] if p["iteration"] == r["iteration"]]
        match = compare(k, pk, [row for row in rows if int(row["kepid"]) == k])
        result["annotations"].append(dict(kic=k, period_days=r["period_days"],
                                          iteration=r["iteration"], **match))
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for f in ("initial", "pool", "seal", "bundle"):
        p.add_argument(f, type=Path)
    a = p.parse_args()
    print(json.dumps(check(*(getattr(a, f).read_bytes() for f in ("initial", "pool", "seal", "bundle"))),
                     indent=2, allow_nan=False))
