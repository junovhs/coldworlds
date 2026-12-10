import numpy as np
import pytest

from src.sde_calibration import KEPLER_YEAR_DAYS, scramble_years


def planted_series():
    rng = np.random.default_rng(1604)
    segments = []
    for year in range(4):
        for season in range(4):
            local = np.arange(2, 86, .3)
            local = local[(local < 22) | (local > 27)]
            t = year * KEPLER_YEAR_DAYS + season * 93 + local
            phase = (t - 51 + 200) % 400 - 200
            f = 1 + rng.normal(0, .00055, len(t)) - .015 * (abs(phase) < .9)
            segments.append((4*year+season, t, f))
    return segments


def test_scrambling_is_reproducible_and_keeps_each_quarter_intact():
    segments = planted_series()
    shifted, mapping = scramble_years(4921121, segments)
    assert mapping == scramble_years(4921121, segments)[1]
    assert set(mapping) == set(mapping.values())
    assert not any(src == dst for src, dst in mapping.items())
    for (old, t, f), (new, ts, fs) in zip(segments, shifted):
        assert old % 4 == new % 4
        assert np.allclose(np.diff(t), np.diff(ts), atol=1e-12, rtol=0)
        assert np.array_equal(f, fs)
    with pytest.raises(ValueError, match="two occupied"):
        scramble_years(4921121, segments[:4])


def test_tls_loses_planted_400_day_period_after_scrambling():
    tls = pytest.importorskip("transitleastsquares").transitleastsquares

    def best_period(parts):
        t = np.concatenate([t for _, t, _ in parts])
        f = np.concatenate([f for _, _, f in parts])
        sequence = np.argsort(t)
        result = tls(t[sequence], f[sequence]).power(period_min=300, period_max=490,
                n_transits_min=2, use_threads=1, show_progress_bar=False, verbose=False)
        return result.period

    segments = planted_series()
    assert abs(best_period(segments) / 400 - 1) < .01
    assert abs(best_period(scramble_years(4921121, segments)[0]) / 400 - 1) > .01
