"""Unit tests for Phase 4B archival-only Gaia DR4 audit logic (CW-CR-024)."""
from __future__ import annotations

import numpy as np

from src.phase4b_gaia_audit import (
    _thiele_innes_to_omega_i,
    classify_lane_a_orbit,
    compute_conjunction_mc,
    is_in_alias_band,
)


def test_alias_bands():
    assert is_in_alias_band(182.5)
    assert is_in_alias_band(365.25)
    assert not is_in_alias_band(120.0)
    assert not is_in_alias_band(500.0)


def test_conjunction_mc_astro_spectro_vs_orbital_degeneracy():
    # Tight well-constrained orbit: AstroSpectroSB1 breaks 180-deg degeneracy so W95_eff == W95_inf,
    # whereas pure Orbital doubles W95_eff across both conjunctions.
    asb1 = compute_conjunction_mc(
        period=200.0,
        period_err=0.5,
        ecc=0.1,
        ecc_err=0.02,
        t_peri=50.0,
        t_peri_err=1.0,
        omega_deg=45.0,
        omega_err_deg=5.0,
        inc_deg=89.5,
        inc_err_deg=1.0,
        m1_msun=1.0,
        is_astro_spectro=True,
        n_mc=4000,
        seed=7,
    )
    orb = compute_conjunction_mc(
        period=200.0,
        period_err=0.5,
        ecc=0.1,
        ecc_err=0.02,
        t_peri=50.0,
        t_peri_err=1.0,
        omega_deg=45.0,
        omega_err_deg=5.0,
        inc_deg=89.5,
        inc_err_deg=1.0,
        m1_msun=1.0,
        is_astro_spectro=False,
        n_mc=4000,
        seed=7,
    )
    assert asb1["w95_eff_d"] == asb1["w95_inf_d"]
    assert orb["w95_eff_d"] > 1.5 * asb1["w95_eff_d"]
    assert asb1["p_tr_mc"] > 0.0


def test_classify_lane_a_orbit_distinguishes_known_harmonic_and_new():
    nea = [{"pl_name": "HD 123 b", "pl_orbper": 500.0}]
    exact = classify_lane_a_orbit(520.0, 10.0, 5.0, 6.0, nea)
    assert exact["classification"] == "known_nea_planet_match"
    assert exact["matched_nea_planets"] == ["HD 123 b"]

    harm = classify_lane_a_orbit(1005.0, 5.0, 5.0, 6.0, nea)
    assert harm["classification"] == "known_nea_harmonic_match"

    unreported = classify_lane_a_orbit(180.0, 2.0, 6.0, 8.0, nea)
    assert unreported["classification"] == "potentially_unreported_substellar"

    stellar = classify_lane_a_orbit(180.0, 2.0, 120.0, 150.0, nea)
    assert stellar["classification"] == "stellar_or_bd_companion"


def test_thiele_innes_inversion_recovers_omega_and_inclination():
    # Forward Gaia convention (Halbwachs et al. 2023), then invert. omega is only
    # defined modulo pi from astrometry. The pre-fix code was off by exactly 90 deg.
    rng = np.random.default_rng(3)
    w, node = rng.uniform(0, 2 * np.pi, (2, 500))
    i = rng.uniform(0.05, np.pi - 0.05, 500)
    a = np.cos(w) * np.cos(node) - np.sin(w) * np.sin(node) * np.cos(i)
    b = np.cos(w) * np.sin(node) + np.sin(w) * np.cos(node) * np.cos(i)
    f = -(np.sin(w) * np.cos(node) + np.cos(w) * np.sin(node) * np.cos(i))
    g = -(np.sin(w) * np.sin(node) - np.cos(w) * np.cos(node) * np.cos(i))
    w_out, i_out = _thiele_innes_to_omega_i(a, b, f, g)
    dw = np.mod(w_out - w, np.pi)
    assert np.all(np.minimum(dw, np.pi - dw) < 1e-9)
    assert np.allclose(i_out, i)


def test_tess_sectors_for_kepler_field_are_northern():
    # The Kepler field was first observed in TESS sectors 14-15; reading tess-point's
    # CCD column instead gave sectors 1-4 (southern sky).
    from src.phase4b_gaia_audit import query_tess_archival_sectors

    sectors = query_tess_archival_sectors(290.0, 44.5)
    assert 14 in sectors and 15 in sectors
    assert not set(sectors) & {1, 2, 3, 4}


def test_gaia_source_ids_parse_exactly():
    from src.phase4b_gaia_audit import _opt_int

    assert _opt_int("1457486023639239170") == 1457486023639239170
    assert _opt_int("7") == 7
    assert _opt_int("") is None
