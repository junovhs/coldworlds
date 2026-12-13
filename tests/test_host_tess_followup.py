import pytest

import src.host_tess_followup as tf


def test_noise_model_scales_monotonically_with_tmag_and_respects_60ppm_floor():
    s6 = tf.sigma_1h_ppm(6.0)
    s10 = tf.sigma_1h_ppm(10.0)
    s14 = tf.sigma_1h_ppm(14.0)
    assert 60.0 < s6 < 70.0
    assert s6 < s10 < s14
    assert tf.ref_snr_12h(10.0, 0.0) > tf.ref_snr_12h(10.0, 1.0)
    assert tf.ref_snr_12h(10.0, 1.0) == pytest.approx(tf.ref_snr_12h(10.0, 0.0) / 2.0)


def test_dilution_policy_never_imputes_zero_contamination_for_bright_stars():
    # Bright star with no contratio stays unknown (not assumed c=0)
    snr, snr_max, st = tf.classify_snr(11.0, None)
    assert snr is None and snr_max >= 7.0 and st == "unknown_bright_no_contratio"

    # Faint star with no contratio is mathematically below SNR 7 for all c >= 0
    snr, snr_max, st = tf.classify_snr(14.0, None)
    assert snr is None and snr_max < 7.0 and st == "faint_below_threshold"

    # Bright star with TIC contratio is computed directly
    snr, snr_max, st = tf.classify_snr(11.0, 0.25)
    assert snr is not None and snr < snr_max and st == "tic_contratio"
