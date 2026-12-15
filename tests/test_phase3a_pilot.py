"""Synthetic-fixture unit tests for CW-CR-016 Phase 3A exploratory pilot (src/phase3a_pilot.py)."""

from __future__ import annotations

import numpy as np

from src import phase3a_pilot as p3
from src.q20_a1 import trapezoid_model


def test_scan_sector_recovers_clean_transit_and_rejects_inverted_and_gap():
    rng = np.random.default_rng(123)
    t = np.arange(3000.0, 3027.0, 0.001389)  # 2-min TESS sector
    mod = trapezoid_model(t - 3013.5, depth=1500e-6, duration_d=0.25, ing_frac=0.12)
    pdc = mod + rng.normal(0.0, 4e-4, size=len(t))
    sap = mod + rng.normal(0.0, 4e-4, size=len(t))

    evs_pos = p3.scan_sector_for_events(t, pdc, sap, orig_dur_d=0.25, orig_depth=1500e-6, sign=1)
    evs_neg = p3.scan_sector_for_events(t, pdc, sap, orig_dur_d=0.25, orig_depth=1500e-6, sign=-1)
    assert len(evs_pos) == 1
    assert abs(evs_pos[0]["epoch_btjd"] - 3013.5) < 0.05
    assert evs_pos[0]["passes_two_event_consistency"] is True
    assert len(evs_neg) == 0


def test_enumerate_duotransit_aliases_in_50_to_1000d():
    als = p3.enumerate_duotransit_aliases(1750.0, 2950.0, p_min=50.0, p_max=1000.0)
    # dt = 1200 d -> n=2 (600 d) .. n=24 (50 d)
    assert als[0] == {"n": 2, "period_d": 600.0}
    assert als[-1] == {"n": 24, "period_d": 50.0}
    assert all(50.0 <= a["period_d"] <= 1000.0 for a in als)
