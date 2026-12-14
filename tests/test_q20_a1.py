"""Synthetic-fixture unit tests for CW-CR-013 Stage A1 elimination engine (src/q20_a1.py).

Strictly uses synthetic data — zero target FITS files are accessed.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest

from src import q20_a1 as a1


def _synthetic_lc(epoch: float, depth: float, dur: float, n_days: float = 10.0, noise: float = 5e-5, seed: int = 42):
    rng = np.random.default_rng(seed)
    t = np.arange(epoch - n_days / 2.0, epoch + n_days / 2.0, a1.KEPLER_CADENCE_D)
    mod = a1.trapezoid_model(t - epoch, depth, dur, ing_frac=0.12)
    pdc = mod + rng.normal(0.0, noise, size=len(t))
    sap = mod + rng.normal(0.0, noise, size=len(t))
    q = np.zeros(len(t), dtype=int)
    return t, pdc, sap, q


def test_min_clean_in_cadences_uses_strict_ceil():
    # 0.5 * 0.708499 / 0.020434 = 17.336 -> ceil = 18 (floor would wrongly be 17)
    assert a1.min_clean_in_cadences(0.708499) == 18
    # Short duration hits floor of 5
    assert a1.min_clean_in_cadences(0.10) == 5


def test_forensics_clean_event_and_inverted_polarity():
    t, pdc, sap, q = _synthetic_lc(epoch=500.0, depth=600e-6, dur=0.70, noise=4e-5, seed=1)
    pos = a1.measure_event_forensics(t, pdc, sap, q, epoch_bkjd=500.0, duration_d=0.70, sign=1)
    neg = a1.measure_event_forensics(t, pdc, sap, q, epoch_bkjd=500.0, duration_d=0.70, sign=-1)
    assert pos["pass_binding"] is True
    assert pos["fail_reasons"] == []
    assert pos["pdc_snr"] >= 5.0 and pos["sap_snr"] >= 3.0
    assert 0.25 <= pos["sap_pdc_ratio"] <= 3.0
    assert neg["pass_binding"] is False
    assert "pdc_nonpositive_depth" in neg["fail_reasons"]


def test_forensics_unrounded_gap_and_qflag_and_sap_ratio_kills():
    # Gap at 0.499 d (< 0.5 d unrounded, even though rounded to 1 decimal is 0.5)
    t, pdc, sap, q = _synthetic_lc(epoch=500.0, depth=600e-6, dur=0.70, noise=4e-5, seed=2)
    keep = ~((t > 500.499) & (t < 500.75))
    r_gap = a1.measure_event_forensics(t[keep], pdc[keep], sap[keep], q[keep], epoch_bkjd=500.0, duration_d=0.70)
    assert r_gap["pass_binding"] is False
    assert "gap_edge_proximity" in r_gap["fail_reasons"]

    # Quality-flag fraction > 0.35
    q_bad = q.copy()
    in_idx = np.where(np.abs(t - 500.0) <= 0.35)[0]
    q_bad[in_idx[: int(math.ceil(0.40 * len(in_idx)))]] = 16
    r_q = a1.measure_event_forensics(t, pdc, sap, q_bad, epoch_bkjd=500.0, duration_d=0.70)
    assert r_q["pass_binding"] is False
    assert "qflag_frac_exceeds_max" in r_q["fail_reasons"]

    # SAP thermal ramp 5x deeper than PDCSAP
    sap_ramp = 1.0 - 5.0 * (1.0 - sap)
    r_sap = a1.measure_event_forensics(t, pdc, sap_ramp, q, epoch_bkjd=500.0, duration_d=0.70)
    assert r_sap["pass_binding"] is False
    assert "sap_pdc_ratio_out_of_bounds" in r_sap["fail_reasons"]


def test_trapezoid_and_pair_gates_pass_and_physical_kills():
    t1, pdc1, sap1, q1 = _synthetic_lc(epoch=700.0, depth=600e-6, dur=0.70, noise=3e-5, seed=10)
    t2, pdc2, sap2, q2 = _synthetic_lc(epoch=1200.0, depth=580e-6, dur=0.70, noise=3e-5, seed=11)
    f1 = a1.measure_event_forensics(t1, pdc1, sap1, q1, 700.0, 0.70)
    f2 = a1.measure_event_forensics(t2, pdc2, sap2, q2, 1200.0, 0.70)
    fit1 = a1.fit_single_trapezoid(t1, pdc1, 700.0, 0.70, crowdsap=0.95, seed=10, n_boot=15)
    fit2 = a1.fit_single_trapezoid(t2, pdc2, 1200.0, 0.70, crowdsap=0.95, seed=11, n_boot=15)
    assert fit1["status"] == "fitted" and fit2["status"] == "fitted"
    assert abs(fit1["depth_corr"] - 600e-6 / 0.95) < 120e-6

    t14_circ = a1.circular_transit_duration_d(500.0, r_star_rsun=1.05, logg_cgs=4.44)
    ev_pass = a1.evaluate_pair_gates(f1, f2, fit1, fit2, r_star_rsun=1.05, t14_circ_d=t14_circ)
    assert ev_pass["pass_binding"] is True, ev_pass["fail_reasons"]

    # KIC 6448890 lesson: red giant T14_circ = 2.5 d -> dur/T14_circ = 0.28 < 0.35 must FAIL
    ev_giant = a1.evaluate_pair_gates(f1, f2, fit1, fit2, r_star_rsun=4.36, t14_circ_d=2.50)
    assert ev_giant["pass_binding"] is False
    assert "duration_outside_physical_t14_circ_bounds" in ev_giant["fail_reasons"]


def test_tpf_difference_image_on_target_vs_blend():
    rng = np.random.default_rng(7)
    ny, nx = 9, 9
    yy, xx = np.mgrid[0:ny, 0:nx]
    t = np.arange(495.0, 505.0, a1.KEPLER_CADENCE_D)
    q = np.zeros(len(t), dtype=int)
    in_mask = np.abs(t - 500.0) <= 0.35

    def _psf(cx, cy, amp):
        return amp * np.exp(-0.5 * (((xx - cx) / 1.0) ** 2 + ((yy - cy) / 1.0) ** 2))

    base = _psf(4.0, 4.0, 10000.0) + 100.0
    # On-target dip of 5%
    cube_on = np.repeat(base[None, :, :], len(t), axis=0)
    cube_on[in_mask] -= _psf(4.0, 4.0, 500.0)
    cube_on += rng.normal(0.0, 1.5, size=cube_on.shape)
    res_on = a1.measure_tpf_difference_image(t, cube_on, q, epoch_bkjd=500.0, duration_d=0.70, seed=7, n_mc=20)
    assert res_on["status"] == "measured"
    assert res_on["offset_arcsec"] < 0.4

    # Off-target blend shifted by (1.5, 0.0) pixels = 5.97 arcsec
    cube_off = np.repeat(base[None, :, :], len(t), axis=0)
    cube_off[in_mask] -= _psf(5.5, 4.0, 500.0)
    cube_off += rng.normal(0.0, 1.5, size=cube_off.shape)
    res_off = a1.measure_tpf_difference_image(t, cube_off, q, epoch_bkjd=500.0, duration_d=0.70, seed=7, n_mc=20)
    assert res_off["status"] == "measured"
    assert res_off["offset_arcsec"] > 4.5
    assert res_off["offset_sigma"] > 5.0


def test_aliases_for_kic_9450647_include_298d_extra_kepler_events_and_nondetection_never_excludes():
    aliases = a1.enumerate_aliases_and_windows(
        t1=697.057247, t2=995.305271, duration_d=0.777985,
        tess_sector_intervals_bkjd={74: [(5485.0, 5512.0)]},
    )
    by_k = {al["k"]: al for al in aliases}
    assert set(by_k.keys()) == {1, 2, 3, 4, 5}
    k1_eps = [w["epoch_bkjd"] for w in by_k[1]["kepler_extra_windows"]]
    # Must include ~398.81 (n=-1) and ~1293.55 (n=+2)
    assert any(abs(e - 398.81) < 0.1 for e in k1_eps)
    assert any(abs(e - 1293.55) < 0.1 for e in k1_eps)

    # Nondetection in a flat high-SNR window must NEVER exclude an alias
    t, pdc, _, q = _synthetic_lc(epoch=398.81, depth=0.0, dur=0.78, noise=2e-5, seed=9)
    res = a1.measure_window_flux(t, pdc, q, epoch_bkjd=398.81, duration_d=0.78, cadence_d=a1.KEPLER_CADENCE_D, expected_depth=300e-6)
    assert res["status"] == "inconclusive_nondetection_not_exclusion"
    assert res["alias_excluded"] is False


def test_control_epochs_avoid_koi_and_freeze_verify_detects_tamper(tmp_path: Path):
    ctrls = a1.generate_control_epochs([697.057, 995.305], koi_period_d=9.94137, koi_t0_bkjd=135.43091, koi_duration_d=0.12)
    assert len(ctrls) == 8
    for c in ctrls:
        cyc = round((c["epoch_bkjd"] - 135.43091) / 9.94137)
        assert abs(c["epoch_bkjd"] - (135.43091 + cyc * 9.94137)) > 0.5

    # Build freeze into tmp_path and verify tamper detection
    fz = tmp_path / "freeze-v1.json"
    info = a1.build_freeze(fz)
    data, sha = a1.verify_freeze(fz)
    assert sha == info["sha256"]
    assert [t["kic"] for t in data["targets"]] == [7757620, 9286088, 9450647]

    fz.write_text(fz.read_text(encoding="utf-8") + " ", encoding="utf-8")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        a1.verify_freeze(fz)
