import numpy as np

from src.calv_mes import duration_noise

TRUTH = {"period_days": 50.0, "epoch": 25.0, "duration_hours": 6.0}


def _curve(red_amp, seed=1):
    rng = np.random.default_rng(seed)
    t = np.arange(0.0, 1400.0, 0.0208333)
    f = 1.0 + rng.normal(0, 2e-4, len(t))
    if red_amp:  # correlated noise on transit timescales: smoothed random walk pieces
        k = np.ones(24) / 24
        f += red_amp * np.convolve(rng.normal(0, 1, len(t)), k, mode="same") * np.sqrt(24)
    phase = ((t - TRUTH["epoch"] + 25.0) % 50.0) - 25.0
    f[np.abs(phase) <= 0.125] -= 1e-4
    return t, f


def test_white_noise_gives_beta_near_one_and_mes_near_white_snr():
    r = duration_noise(*_curve(0.0), TRUTH)
    assert 0.85 < r["beta"] < 1.15
    assert r["transits"] == 28
    # white SNR uses every in-transit cadence; MES uses duration means: equal for white noise
    assert abs(r["mes"] / r["white_snr"] - 1) < 0.2


def test_red_noise_inflates_beta_and_cuts_mes_below_white_snr():
    white = duration_noise(*_curve(0.0), TRUTH)
    red = duration_noise(*_curve(2e-4), TRUTH)
    assert red["beta"] > 2.0
    assert red["mes"] < 0.6 * red["white_snr"]
    assert red["mes"] < white["mes"]
