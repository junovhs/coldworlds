"""Deterministic synthetic cold-planet injections (pipeline.3: 5% of every shard).

Selection and parameters derive only from SHA-256(seed:archive_id), so the same
shard always gets the same injections. The model is TLS's bundled limb-darkened
transit model (a batman-equivalent), so no extra dependency is needed.
Truth goes to a separate file; search receipts never contain it.
"""
import hashlib

import numpy as np

SEED = "coldworlds-p1-inject-v1"
FRACTION_MOD = 20                 # 1 in 20 stars = 5%
PERIOD_DAYS = (30.0, 700.0)       # log-uniform
RADIUS_EARTH = (2.0, 15.0)        # log-uniform, Sun-like host assumed
R_SUN_IN_R_EARTH = 109.1
AU_IN_R_SUN = 215.03
LIMB = [0.4, 0.25]                # quadratic, typical Kepler-band G dwarf


def _rng(archive_id):
    h = hashlib.sha256(f"{SEED}:{archive_id}".encode()).digest()
    return int.from_bytes(h[:8], "big"), np.random.default_rng(int.from_bytes(h[8:16], "big"))


def plan(archive_id, t_start):
    """Return injection truth for this star, or None if it is not selected."""
    sel, rng = _rng(archive_id)
    if sel % FRACTION_MOD:
        return None
    period = float(np.exp(rng.uniform(*np.log(PERIOD_DAYS))))
    radius = float(np.exp(rng.uniform(*np.log(RADIUS_EARTH))))
    impact = float(rng.uniform(0, 0.9))
    a = (period / 365.25) ** (2 / 3) * AU_IN_R_SUN          # Kepler III, 1 Msun, in R_sun
    k = radius / R_SUN_IN_R_EARTH
    inc = float(np.degrees(np.arccos(impact / a)))
    t0 = float(t_start + rng.uniform(0, period))
    dur = period / np.pi * np.arcsin(np.sqrt((1 + k) ** 2 - impact ** 2) / (a * np.sin(np.radians(inc))))
    return {"period_days": period, "epoch": t0, "radius_earth": radius, "rp_over_rs": k,
            "a_over_rs": a, "impact": impact, "inc_deg": inc, "duration_hours": float(dur * 24),
            "depth_approx": k ** 2}


def model(t, truth):
    from transitleastsquares.transit_model import light_curve
    return light_curve(np.asarray(t, float), truth["epoch"], truth["period_days"], truth["rp_over_rs"],
                       truth["a_over_rs"], truth["inc_deg"], 0.0, 90.0, LIMB, "quadratic")
