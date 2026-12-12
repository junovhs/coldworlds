import numpy as np

from src.ephem_refine import refine
from src.vetting_eb import _trapezoid

P_TRUE, T0_TRUE, DUR, DEPTH = 87.31234, 140.4321, 0.35, 1.5e-3


def _curve(seed, ttv=0.0):
    rng = np.random.default_rng(seed)
    t = np.arange(120.0, 1590.0, 1 / 48)
    f = 1.0 + rng.normal(0, 3e-4, t.size)
    for n in range(0, 17):
        tc = T0_TRUE + n * P_TRUE + ttv * np.sin(n)
        f -= DEPTH * _trapezoid(t - tc, DUR, 0.15)
    return t, f


def test_recovers_off_grid_period_from_a_wrong_start_with_honest_errors():
    pulls = []
    for seed in range(12):
        t, f = _curve(seed)
        e = refine(t, f, P_TRUE * (1 + 3e-5), T0_TRUE + 0.02, DUR)   # TLS-like grid error: 3.8 min/cycle, 29 min epoch
        assert e and e["n_events"] >= 14
        n = round((1500 - e["t0"]) / e["period"])
        pred = e["t0"] + n * e["period"]
        truth = T0_TRUE + n * P_TRUE
        sigma = np.sqrt(e["var_t0"] + n * n * e["var_p"] + 2 * n * e["cov"])
        pulls.append((pred - truth) / sigma)
        assert abs(pred - truth) * 24 < 0.25          # within 15 minutes, against a 46-minute start error
    assert np.mean(np.abs(pulls) <= 2) >= 0.75         # errors are honest, not 7x too tight


def test_timing_scatter_widens_the_errors():
    t, f = _curve(1)
    calm = refine(t, f, P_TRUE, T0_TRUE, DUR)
    t, f = _curve(1, ttv=0.03)                         # 43-minute timing variations
    wobbly = refine(t, f, P_TRUE, T0_TRUE, DUR)
    assert wobbly["chi2r"] > 3 and wobbly["var_p"] > 4 * calm["var_p"]
