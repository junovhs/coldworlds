"""Unit tests for CW-CR-019 Phase 3C 508-host empirical null & 500-injection calibration."""

from __future__ import annotations

import pytest

from src import phase3c_calibration as p3c


def test_clopper_pearson_upper_95_matches_cw_cr_019():
    # 0/508 -> 1 - 0.05^(1/508) = 0.005880... -> 16 * 0.005880 = 0.0941 <= 0.10
    p0 = p3c.clopper_pearson_upper_95(0, 508)
    assert p0 == pytest.approx(0.005880, rel=1e-3)
    assert 16.0 * p0 <= 0.10

    # 1/508 -> ~0.00931 -> 16 * 0.00931 = 0.149 > 0.10
    p1 = p3c.clopper_pearson_upper_95(1, 508)
    assert p1 > p0
    assert 16.0 * p1 > 0.10
