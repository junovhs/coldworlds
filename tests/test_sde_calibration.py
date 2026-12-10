import numpy as np

from src.sde_calibration import invert_flux


def test_inversion_keeps_baseline_and_flips_dips():
    signal = np.array([1., 1., .96, 1.01, 1.])
    np.testing.assert_allclose(invert_flux(signal), [1., 1., 1.04, .99, 1.])
