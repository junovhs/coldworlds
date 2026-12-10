import numpy as np
import pytest

from src.vetting_photometry import folded_profile


def test_fold_preserves_dims_and_center_for_explicit_bkjd():
    epoch = 532.375
    period = 53.
    phase = np.linspace(-.8, .8, 81)
    t = np.concatenate([epoch + n * period + phase for n in range(3)])
    flux = np.tile(2. * np.where(abs(phase) < .09, .999, 1.), 3)
    error = np.full(len(t), .0003)
    folded = folded_profile(t, flux, error, period, epoch, .2)
    x, y = np.asarray(folded["delta_days"]), np.asarray(folded["relative_flux"])
    assert (np.diff(x) >= 0).all()
    assert np.median(y[abs(x) < .07]) == pytest.approx(.999)
    assert np.median(y[(abs(x) > .2)]) == pytest.approx(1.)
    assert np.median(folded["formal_flux_error"]) == pytest.approx(.00015)
    assert (np.abs(x) <= .4).all()
    with pytest.raises(ValueError, match="Not enough cadences"):
        folded_profile(t[:4], flux[:4], error[:4], period, epoch, .2)
