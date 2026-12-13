"""Host metadata segments must preserve the cadence timestamps the window score reads (HOSTS-15)."""

import numpy as np

from src.host_metadata import CADENCE_D, segments, segments_to_times
from src.host_selection import kepler_window


def test_segments_round_trip_and_keep_the_window_score():
    t = np.arange(131.5, 1591.0, CADENCE_D)
    keep = ~(((t % 93.0) > 89.0) | ((t > 400) & (t < 430)))  # quarterly downlinks and a long gap
    keep[::97] = False  # scattered quality-flagged cadences
    times = t[keep]
    segs = segments(times)
    assert sum(n for _, _, n in segs) == times.size
    rebuilt = segments_to_times(segs)
    assert rebuilt.size == times.size and np.abs(rebuilt - times).max() < 1e-3
    assert kepler_window(rebuilt)[0] == kepler_window(times)[0]
    # every missing cadence starts a new segment, so the rebuild stays exact; still far smaller than the cadences
    assert len(segs) < times.size / 50
