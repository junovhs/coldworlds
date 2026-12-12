"""Scorer guards that would silently inflate the control-bench recovery rate."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from src.control_bench import run_score, score_control

ROW = {"pl_name": "Test b", "pl_orbper_days": 100.0, "pl_tranmid_bjd": 2454833.0 + 150.0,
       "pl_trandur_hr": 12.0}


def receipt(sde, coverage=((100.0, 400.0),), events=(), snrs=(8.0, 8.0, 8.0)):
    windows = [{"epoch": e, "cadences": 10} for e in (150.0, 250.0, 350.0)]
    return {"mission": "Kepler", "archive_id": 1, "time_format": "bkjd", "coverage": [list(c) for c in coverage],
            "segments": [{"events": list(events)}],
            "periodic": {"peaks": [{"iteration": 0, "period_days": 100.0, "sde": sde, "windows": windows,
                                     "vetting": {"snr_per_transit": list(snrs)}}]}}


class ScoreControlTests(unittest.TestCase):
    def test_correct_orbit_above_threshold_is_recovered(self):
        self.assertEqual(score_control(ROW, receipt(sde=12.0))["recovered_by"], "periodic")

    def test_correct_orbit_resting_on_one_transit_is_not_credited(self):
        # READY-01: flipped-noise peaks look like this; the right period alone is not enough.
        self.assertFalse(score_control(ROW, receipt(sde=30.0, snrs=(25.0, 0.5, 0.3)))["recovered"])

    def test_correct_orbit_below_sde_threshold_is_not_credited(self):
        self.assertFalse(score_control(ROW, receipt(sde=5.0))["recovered"])

    def test_single_dip_credit_only_when_fewer_than_two_transits_observed(self):
        dip = [{"epoch": 150.05, "snr": 9.0}]
        many = receipt(sde=None, events=dip)
        self.assertFalse(score_control(ROW, many)["recovered"])  # 3 transits observed: one dip is not enough
        one = receipt(sde=None, coverage=((120.0, 200.0),), events=dip)
        self.assertEqual(score_control(ROW, one)["recovered_by"], "single_dip")

    def test_two_dips_at_the_same_transit_are_not_paired_dips(self):
        same = receipt(sde=None, events=[{"epoch": 150.05, "snr": 9.0}, {"epoch": 150.07, "snr": 9.0}])
        self.assertFalse(score_control(ROW, same)["recovered"])
        apart = receipt(sde=None, events=[{"epoch": 150.05, "snr": 9.0}, {"epoch": 250.02, "snr": 9.0}])
        self.assertEqual(score_control(ROW, apart)["recovered_by"], "paired_dips")


class SealTests(unittest.TestCase):
    def _dir(self, d, receipts):
        d = Path(d)
        (d / "inputs").write_text("{}")
        seal = {"search_manifest_sha256": hashlib.sha256(b"{}").hexdigest(), "receipts": receipts, "failures": {}}
        (d / "sealed.json").write_text(json.dumps(seal))
        return d

    def test_receipt_edited_after_sealing_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            d = self._dir(d, {"kepler-1.json": "0" * 64})
            (d / "kepler-1.json").write_text("{}")
            with self.assertRaisesRegex(ValueError, "changed after sealing"):
                run_score(d / "bench", d, d / "inputs", d / "targets")

    def test_receipt_added_after_sealing_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            d = self._dir(d, {})
            (d / "kepler-1.json").write_text("{}")
            with self.assertRaisesRegex(ValueError, "added after sealing"):
                run_score(d / "bench", d, d / "inputs", d / "targets")

    def test_seal_from_a_different_manifest_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            d = self._dir(d, {})
            (d / "inputs").write_text('{"other": 1}')
            with self.assertRaisesRegex(ValueError, "not made from this search manifest"):
                run_score(d / "bench", d, d / "inputs", d / "targets")


if __name__ == "__main__":
    unittest.main()


def test_wotan_window_defaults_to_v1_and_is_recorded(monkeypatch):
    from src import control_bench
    monkeypatch.delenv("COLDWORLDS_WOTAN_WINDOW", raising=False)
    assert control_bench.wotan_window() == 3.0 == control_bench.WOTAN_WINDOW_DAYS
    monkeypatch.setenv("COLDWORLDS_WOTAN_WINDOW", "1.5")
    assert control_bench.wotan_window() == 1.5
