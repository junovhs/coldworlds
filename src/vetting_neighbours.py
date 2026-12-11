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


def _flat(t, f):
    from wotan import flatten
    from src.control_bench import TLS_BIN_DAYS, _bin
    good = np.isfinite(t) & np.isfinite(f) & (f > 0)
    t, f = t[good], f[good] / np.median(f[good])
    if t.size < 100:
        return None, None
    tb, fb = _bin(t, f, TLS_BIN_DAYS)
    flat = flatten(tb, fb, method="biweight", window_length=3.0, break_tolerance=0.5)
    ok = np.isfinite(flat)
    return tb[ok], flat[ok]


def _z(tb, flat, t0, duration, sigma):
    inside = np.abs(tb - t0) <= duration / 2
    n = int(np.count_nonzero(inside))
    if n == 0:
        return None
    return float((np.mean(flat[inside]) - 1.0) / (sigma / np.sqrt(n)))


def window_z(t, f, t0, duration):
    """Mean flattened flux within +-duration/2 of t0, as a z-score against the quarter's robust scatter."""
    tb, flat = _flat(t, f)
    if tb is None:
        return None
    sigma = 1.4826 * np.median(np.abs(flat - np.median(flat)))
    if not sigma > 0:
        return None
    return _z(tb, flat, t0, duration, sigma)


MIN_WINDOWS = 99   # CAL-V Amendment 2: p resolution must reach 0.01


def window_p(t, f, t0, duration):
    """(z, p, n_windows): the event window's z ranked against the same star's own windows of the same
    width across the quarter (stride duration/4, windows overlapping the event excluded). Red noise
    raises every window's |z| alike, so p stays calibrated where the white-noise z does not.
    p = (1 + #{|z_win| >= |z_event|}) / (1 + N)."""
    tb, flat = _flat(t, f)
    if tb is None:
        return None, None, 0
    sigma = 1.4826 * np.median(np.abs(flat - np.median(flat)))
    if not sigma > 0:
        return None, None, 0
    z0 = _z(tb, flat, t0, duration, sigma)
    if z0 is None:
        return None, None, 0
    zs = []
    for c in np.arange(tb[0] + duration / 2, tb[-1] - duration / 2, duration / 4):
        if abs(c - t0) < duration:
            continue
        z = _z(tb, flat, c, duration, sigma)
        if z is not None:
            zs.append(abs(z))
    zs = np.asarray(zs)
    return z0, float((1 + np.count_nonzero(zs >= abs(z0))) / (1 + zs.size)), int(zs.size)


def _segment_at(t, segments):
    for s in segments:
        if s["t_start"] <= t <= s["t_end"]:
            return s
    return None


def coincidence(kic, receipt, peak, index, max_neighbours=8, z_cut=3.0, seed="coldworlds-vet-nbr-v1", p_cut=None):
    """Per event: neighbours checked and how many show |z| >= z_cut at the event time. With p_cut (CAL-V
    Amendment 2), a neighbour counts only with >= MIN_WINDOWS windows and is a hit at empirical p <= p_cut."""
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
        zs, ps = [], []
        for nk, key in pool[:max_neighbours]:
            p = None
            try:
                lc = read_quarter(key)
                t, f = np.asarray(lc.time.value, float), np.asarray(lc.flux.value, float)
                if p_cut is None:
                    z = window_z(t, f, t0, peak["duration_days"])
                else:
                    z, p, nwin = window_p(t, f, t0, peak["duration_days"])
                    if nwin < MIN_WINDOWS:
                        z = None
            except Exception:     # a neighbour that can't be read is skipped, not counted
                z = None
            if z is not None:
                zs.append(round(z, 2))
                if p_cut is not None:
                    ps.append(round(p, 4))
        hits = sum(abs(z) >= z_cut for z in zs) if p_cut is None else sum(p <= p_cut for p in ps)
        ev = {"epoch": t0, "quarter": seg["quarter"], "channel": seg["channel"],
              "checked": len(zs), "hits": hits, "z": zs}
        if p_cut is not None:
            ev["p"] = ps
        out.append(ev)
    checked = [e for e in out if e["checked"]]
    return {"events": out,
            "max_hit_fraction": max((e["hits"] / e["checked"] for e in checked), default=None),
            "events_with_hits": sum(e["hits"] > 0 for e in checked),
            "events_checked": len(checked)}
