import numpy as np

from src.r1_ttv_check import aligned, cause


def test_aligned_finds_shifted_transits_that_a_linear_fold_misses():
    t = np.arange(0.0, 1000.0, 0.0204)
    f = np.ones_like(t)
    period, t0, dur = 50.0, 10.0, 0.2
    shifts = 0.4 * np.sin(np.arange(25) / 3.0)            # +-10 h TTVs
    for n, s in enumerate(shifts):
        f[np.abs(t - (t0 + n * period + s)) <= dur / 2] -= 1e-3
    d, o = aligned(t, f, period, t0, dur)
    assert len(d) >= 20 and np.median(d) > 0.9e-3
    assert np.allclose(o[:20], shifts[:20], atol=0.03)


def test_cause_order():
    base = {"own_clipped": 0.0, "null_mes": [3.0, 4.0, 5.0], "offset_rms_h": 6.0, "duration_h": 4.0}
    assert cause({**base, "own_clipped": 0.3, "aligned_mes": 20, "linear_mes": 2}) == "mask_overlap"
    assert cause({**base, "aligned_mes": 12.0, "linear_mes": 3.0}) == "ttv_smeared"
    assert cause({**base, "aligned_mes": 6.0, "linear_mes": 3.0}) == "faint"
    assert cause({**base, "aligned_mes": 9.5, "linear_mes": 3.0}) == "unexplained"
