"""Vetting v1: same-channel coincidence (VET-06; Science 2026-12-11, Q1 rank 1; DR25 'Skye'-like logic).

A real transit happens in one star. A detector systematic (rolling band, Argabrightening, thermal or
background events) shows up at the same time in other stars on the same CCD channel. For each
data-bearing event of a peak, fetch only that quarter's light curve for up to N neighbours on the same
channel (taken from other receipts' segment_context), flatten it the same way as the search does, and
measure the neighbour's mean flux in the event window as a z-score. Either sign counts: reflected nulls
turn neighbours' bright excursions into the target's dips. Thresholds are tuned on the CAL-V tuning half.
"""
import random
from collections import defaultdict

import numpy as np


def build_index(receipts):
    """{(quarter, channel): [(kic, key), ...]} from receipts that carry segment_context."""
    idx = defaultdict(list)
    for r in receipts:
        for s in r.get("segment_context") or []:
            if s.get("quarter") is not None and s.get("channel") is not None:
                idx[int(s["quarter"]), int(s["channel"])].append((int(r["archive_id"]), s["key"]))
    return idx


def window_z(t, f, t0, duration):
    """Mean flattened flux within +-duration/2 of t0, as a z-score against the quarter's robust scatter."""
    from wotan import flatten
    from src.control_bench import TLS_BIN_DAYS, _bin
    good = np.isfinite(t) & np.isfinite(f) & (f > 0)
    t, f = t[good], f[good] / np.median(f[good])
    if t.size < 100:
        return None
    tb, fb = _bin(t, f, TLS_BIN_DAYS)
    flat = flatten(tb, fb, method="biweight", window_length=3.0, break_tolerance=0.5)
    ok = np.isfinite(flat)
    tb, flat = tb[ok], flat[ok]
    inside = np.abs(tb - t0) <= duration / 2
    n = int(np.count_nonzero(inside))
    if n == 0:
        return None
    sigma = 1.4826 * np.median(np.abs(flat - np.median(flat)))
    if not sigma > 0:
        return None
    return float((np.mean(flat[inside]) - 1.0) / (sigma / np.sqrt(n)))


def _segment_at(t, segments):
    for s in segments:
        if s["t_start"] <= t <= s["t_end"]:
            return s
    return None


def coincidence(kic, receipt, peak, index, max_neighbours=8, z_cut=3.0, seed="coldworlds-vet-nbr-v1"):
    """Per event: neighbours checked and how many show |z| >= z_cut at the event time."""
    from src.kepler_stream import read_quarter
    from src.vetting_v1 import to_original_times
    rng = random.Random(f"{seed}:{kic}:{peak['iteration']}")
    out = []
    shown = [w["epoch"] for w in peak["windows"] if w.get("cadences", 0) > 0]
    for t0 in to_original_times(receipt, shown):   # scrambled nulls: back to the detector's real time
        seg = _segment_at(t0, receipt.get("segment_context") or [])
        if seg is None or seg.get("channel") is None:
            out.append({"epoch": t0, "checked": 0, "hits": 0, "z": []})
            continue
        pool = [p for p in index.get((int(seg["quarter"]), int(seg["channel"])), []) if p[0] != kic]
        rng.shuffle(pool)
        zs = []
        for nk, key in pool[:max_neighbours]:
            try:
                lc = read_quarter(key)
                z = window_z(np.asarray(lc.time.value, float), np.asarray(lc.flux.value, float),
                             t0, peak["duration_days"])
            except Exception:     # a neighbour that can't be read is skipped, not counted
                z = None
            if z is not None:
                zs.append(round(z, 2))
        out.append({"epoch": t0, "quarter": seg["quarter"], "channel": seg["channel"],
                    "checked": len(zs), "hits": sum(abs(z) >= z_cut for z in zs), "z": zs})
    checked = [e for e in out if e["checked"]]
    return {"events": out,
            "max_hit_fraction": max((e["hits"] / e["checked"] for e in checked), default=None),
            "events_with_hits": sum(e["hits"] > 0 for e in checked),
            "events_checked": len(checked)}
