"""Unit tests for CW-CR-014 Option B TESS Tier A scoping engine (src/tess_scoping.py).

Strictly tests analytical physics, window functions, red-noise yield math, and freeze verification
with zero network calls or FITS downloads.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from src import tess_scoping as ts


def test_tess_noise_and_red_noise_snr_scaling():
    s9 = ts.tess_sigma_1h_ppm(9.0)
    s115 = ts.tess_sigma_1h_ppm(11.5)
    assert 100.0 < s9 < s115 < 700.0

    # Doubling red-noise beta must halve per-transit SNR exactly
    snr_b1 = ts.per_transit_snr_beta(rp_rearth=6.0, period_d=150.0, tmag=11.0, beta=1.0)
    snr_b2 = ts.per_transit_snr_beta(rp_rearth=6.0, period_d=150.0, tmag=11.0, beta=2.0)
    assert snr_b1 == pytest.approx(2.0 * snr_b2, rel=1e-6)
    assert snr_b2 > 5.0

    # Dilution contratio=1.0 (equal-brightness blend) must halve apparent depth & SNR
    snr_dil = ts.per_transit_snr_beta(rp_rearth=6.0, period_d=150.0, tmag=11.0, beta=2.0, dilution_contratio=1.0)
    assert snr_dil == pytest.approx(0.5 * snr_b2, rel=1e-6)


def test_window_prob_ge_k_monotonic():
    # Two 300-day continuous observing blocks separated by 365 days (CVZ-like)
    intervals = [(0.0, 300.0), (665.0, 965.0)]
    p2_short = ts.window_prob_ge_k(100.0, intervals, k=2)
    p2_long = ts.window_prob_ge_k(700.0, intervals, k=2)
    p1_long = ts.window_prob_ge_k(700.0, intervals, k=1)
    assert p2_short > 0.95
    assert 0.0 < p2_long < p1_long <= 1.0


def test_scoping_freeze_verifies_on_main():
    fz = Path("docs/reports/TESS-SCOPING/scoping-freeze-v1.json")
    data, sha = ts.verify_freeze(fz)
    assert data["schema"] == "coldworlds-tess-option-b-scoping-freeze-v1"
    assert len(sha) == 64
