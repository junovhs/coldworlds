import numpy as np

from src.vetting_photometry import fixed_ephemeris_stats


def test_bls_recovers_opposition_and_refuses_to_measure_a_gap():
    t = np.arange(0, 55, .03)
    p, epoch, dur = 10, 4, .72
    ph = ((t - epoch + p/2) % p) - p/2
    y = 1 - .01 * (abs(ph) < dur/2) - .003 * (abs(abs(ph) - p/2) < dur/2)
    dy = np.full(len(t), .001)
    baseline = fixed_ephemeris_stats(t, y, dy, p, epoch, dur)
    assert abs(baseline["depth_phased"]["depth_ppm"] - 3000) < 700
    with_gap = abs(abs(ph) - p/2) > dur
    hole = fixed_ephemeris_stats(t[with_gap], y[with_gap], dy[with_gap], p, epoch, dur)
    assert hole["depth_phased"] == {"cadences": 0, "depth_ppm": None, "formal_error_ppm": None}
    assert abs(hole["depth"]["depth_ppm"] - 10000) < 50
