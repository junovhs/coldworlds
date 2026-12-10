"""Proposed strict orbit-match tests. No benchmark ephemerides are loaded."""
import unittest
from src.blind_score import orbit_match


class OrbitMatchTests(unittest.TestCase):
    def test_matching_covered_windows(self):
        peak = {"period_days":100, "windows":[{"epoch":50,"cadences":5},{"epoch":150,"cadences":6}]}
        result = orbit_match(peak, 2457050, 100, 12, "btjd")
        self.assertTrue(result["orbit_match"])

    def test_alias_and_single_window_are_not_orbit_recovery(self):
        one = {"period_days":100, "windows":[{"epoch":50,"cadences":5},{"epoch":150,"cadences":0}]}
        alias = {"period_days":200, "windows":[{"epoch":50,"cadences":5},{"epoch":250,"cadences":6}]}
        for guess in (one, alias):
            self.assertFalse(orbit_match(guess, 2457050,100,12,"btjd")["orbit_match"])

    def test_wrong_phase_is_not_recovery(self):
        guess = {"period_days":100, "windows":[{"epoch":55,"cadences":5},{"epoch":155,"cadences":6}]}
        self.assertFalse(orbit_match(guess, 2457050,100,12,"btjd")["orbit_match"])
