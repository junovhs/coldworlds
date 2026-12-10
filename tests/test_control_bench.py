"""Scorer guards that would silently inflate the control-bench recovery rate."""
import json
import tempfile
import unittest
from pathlib import Path

from src.control_bench import run_score, score_control

ROW = {"pl_name": "Test b", "pl_orbper_days": 100.0, "pl_tranmid_bjd": 2454833.0 + 150.0,
       "pl_trandur_hr": 12.0}


def receipt(sde, coverage=((100.0, 400.0),), events=()):
    windows = [{"epoch": e, "cadences": 10} for e in (150.0, 250.0, 350.0)]
    return {"mission": "Kepler", "archive_id": 1, "time_format": "bkjd", "coverage": [list(c) for c in coverage],
            "segments": [{"events": list(events)}],
            "periodic": {"peaks": [{"iteration": 0, "period_days": 100.0, "sde": sde, "windows": windows}]}}


class ScoreControlTests(unittest.TestCase):
    def test_correct_orbit_above_threshold_is_recovered(self):
        self.assertEqual(score_control(ROW, receipt(sde=12.0))["recovered_by"], "periodic")

    def test_correct_orbit_below_sde_threshold_is_not_credited(self):
        self.assertFalse(score_control(ROW, receipt(sde=5.0))["recovered"])

    def test_single_dip_credit_only_when_fewer_than_two_transits_observed(self):
        dip = [{"epoch": 150.05, "snr": 9.0}]
        many = receipt(sde=None, events=dip)
        self.assertFalse(score_control(ROW, many)["recovered"])  # 3 transits observed: one dip is not enough
        one = receipt(sde=None, coverage=((120.0, 200.0),), events=dip)
        self.assertEqual(score_control(ROW, one)["recovered_by"], "single_dip")


class SealTests(unittest.TestCase):
    def test_receipt_edited_after_sealing_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "kepler-1.json").write_text("{}")
            (d / "sealed.json").write_text(json.dumps({"receipts": {"kepler-1.json": "0" * 64}, "failures": {}}))
            with self.assertRaisesRegex(ValueError, "changed after sealing"):
                run_score(d / "bench", d, d / "inputs", d / "targets")


if __name__ == "__main__":
    unittest.main()
