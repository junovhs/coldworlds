import numpy as np

from src.vetting_centroids import difference_stamp


def test_balanced_pixel_baseline_recovers_localized_loss():
    t = np.array([-1.8, -1.5, -1.2, -.2, 0., .2, 1.2, 1.5, 1.8, 1.9])
    flux = np.full((len(t), 2, 2), 100.)
    flux[:3] -= 8
    flux[6:] += 8
    flux[3:6, 1, 0] -= 4
    flux[3, 0, 1] = np.nan
    aperture = np.array([[True, False], [True, True]])
    result = difference_stamp(t, flux, aperture, 0., 1.)
    assert result["cadences"] == [3, 3, 4]
    assert result["difference_electrons_per_s"] == [[0., None], [4., 0.]]
    assert result["baseline_drift_electrons_per_s"][0][0] == 16.
    assert result["pipeline_aperture"] == aperture.tolist()


def test_unbracketed_stamp_is_not_reported_as_zero():
    t = np.array([-1.8, -1.5, -1.2, -.2, 0., .2])
    result = difference_stamp(t, np.ones((len(t), 1, 1)), [[True]], 0., 1.)
    assert result == {"status": "insufficient_local_coverage", "cadences": [3, 3, 0]}
