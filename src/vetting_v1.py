"""Vetting v1 features that need only a CAL-V-style receipt (VET-06; Science 2026-12-11, Q1 ranking 2, 4, 5).

Per DEC-14-passing peak this returns the features the v1 rule is tuned on: where each data-bearing transit
sits relative to data edges and gaps, how many seasons and detector channels the events span, whether the
period is in the Kepler-year zone (335-410 d, where the phase flag is uninformative), the Kepler-year phase
arc, and the search pass and SDE. Thresholds are NOT set here; they are tuned on the tuning half only and
frozen in a numbered decision before the held-out half is read.
"""
import math

KEPLER_YEAR = 372.53
PHASE_ZERO_BKJD = 169.52          # start of Q2
YEAR_ZONE = (335.0, 410.0)        # +-10% of the Kepler year (Science Q1)
SUN_DURATION_1YR_DAYS = 0.54      # central transit of a Sun-like star at P = 1 yr (13 h); scales as P^(1/3)


def duration_ratio(peak):
    """Fitted duration over the central-transit duration of a Sun-like star at this period (VET-13).
    Null false alarms pile up at TLS's short-duration floor (about 0.25-0.33); confirmed KOIs sit above 0.39."""
    d = peak.get("duration_days")
    if d is None:
        return None
    return float(d / (SUN_DURATION_1YR_DAYS * (peak["period_days"] / 365.25) ** (1 / 3)))


def events(peak):
    """Times of the transits that have at least one in-window cadence."""
    return [w["epoch"] for w in peak["windows"] if w.get("cadences", 0) > 0]


def _segment_of(t, segments):
    for s in segments:
        if s["t_start"] - 0.5 <= t <= s["t_end"] + 0.5:
            return s
    return None


def edge_distance(t, segments):
    """Days from t to the nearest data edge: a product boundary or either side of an internal gap.
    0 if t falls outside any product or inside a gap."""
    seg = _segment_of(t, segments)
    if seg is None or not (seg["t_start"] <= t <= seg["t_end"]):
        return 0.0
    edges = [seg["t_start"], seg["t_end"]]
    for a, b in seg["gaps"]:
        if a < t < b:
            return 0.0
        edges += [a, b]
    return float(min(abs(t - e) for e in edges))


def phase_arc(times):
    """Smallest arc of Kepler-year phase (0-1) containing every event."""
    ph = sorted(((t - PHASE_ZERO_BKJD) % KEPLER_YEAR) / KEPLER_YEAR for t in times)
    if len(ph) < 2:
        return 0.0
    gaps = [(ph[(i + 1) % len(ph)] - ph[i]) % 1 for i in range(len(ph))]
    return 1 - max(gaps)


def to_original_times(receipt, ts):
    """Scrambled receipts search shifted time; segment_context is in original time. Each product moved by
    (new - old) years, where old = quarter // 4; find the shifted product containing the event and undo
    that product's shift."""
    perm = receipt.get("year_block_old_to_new")
    if not perm:
        return list(ts)
    perm = {int(k): int(v) for k, v in perm.items()}
    year = receipt["year_length_days"]
    shifted = []
    for s in receipt.get("segment_context") or []:
        if s.get("quarter") is None:
            continue
        old = int(s["quarter"]) // 4
        shift = (perm.get(old, old) - old) * year
        shifted.append((s["t_start"] + shift - 0.5, s["t_end"] + shift + 0.5, shift))
    out = []
    for t in ts:
        hits = [sh for a, b, sh in shifted if a <= t <= b]
        out.append(t - hits[0] if hits else t)
    return out


def features(receipt, peak, near_days=(0.5, 1.0, 1.5)):
    from src.transit_consistency import consistency
    segs = receipt.get("segment_context") or []
    ts = to_original_times(receipt, events(peak))
    dist = [edge_distance(t, segs) for t in ts] if segs else []
    found = [_segment_of(t, segs) for t in ts] if segs else []
    period = peak["period_days"]
    f = {"pass_number": peak["iteration"] + 1, "sde": peak["sde"], "period_days": period,
         "n_events": len(ts), "in_year_zone": YEAR_ZONE[0] <= period <= YEAR_ZONE[1],
         "year_phase_arc": phase_arc(ts), "has_context": bool(segs), "duration_ratio": duration_ratio(peak),
         "n_good": consistency(peak)["good"]}
    if segs:
        f["edge_days"] = dist
        f["min_edge_days"] = min(dist) if dist else None
        for d in near_days:
            f[f"frac_within_{d}d"] = sum(x < d for x in dist) / len(dist) if dist else None
        f["n_seasons"] = len({s.get("season") for s in found if s})
        f["n_channels"] = len({s.get("channel") for s in found if s})
        f["channels"] = sorted({s.get("channel") for s in found if s and s.get("channel") is not None})
    return f


def in_band(period, lo=300.0, hi=700.0):
    return lo <= period <= hi and not math.isnan(period)
