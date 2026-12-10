import numpy as np

from src.vetting_centroids import window_centroids


def test_centroid_diagnostic_requires_bracketing_and_preserves_pixel_shift():
    t = np.arange(-2.5, 2.5, .05)
    col = 10 + .02 * (abs(t) < .5)
    row = np.full(len(t), 20)
    both = window_centroids(t, col, row, 0, 1)
    assert both["status"] == "descriptive_only"
    assert np.isclose(both["column"]["shift_pixel"], .02)
    before_only = t <= .5
    assert window_centroids(t[before_only], col[before_only], row[before_only], 0, 1)[
        "status"] == "insufficient_local_coverage"
