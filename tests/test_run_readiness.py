"""The runner must refuse long runs that haven't passed readiness (docs/runs/README.md)."""
import json
import tempfile
import unittest
from pathlib import Path

from src.shard_run import readiness


def shard(n):
    return {"shard": "T-01", "targets": [{"mission": "Kepler", "archive_id": i + 1} for i in range(n)]}


class ReadinessTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.runs, self.out = self.root / "runs", self.root / "out"
        self.runs.mkdir(); self.out.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_small_runs_need_nothing(self):
        self.assertIsNone(readiness(shard(200), self.out, self.runs))

    def test_large_run_refused_without_plan_approval_or_pilot(self):
        with self.assertRaisesRegex(SystemExit, "needs run plan"):
            readiness(shard(201), self.out, self.runs)
        (self.runs / "T-01.md").write_text("Status: draft\nexpected_hours: 3\n")
        with self.assertRaisesRegex(SystemExit, "not approved"):
            readiness(shard(201), self.out, self.runs)
        (self.runs / "T-01.md").write_text("Status: approved\nexpected_hours: 3\n")
        with self.assertRaisesRegex(SystemExit, "no passing pilot"):
            readiness(shard(201), self.out, self.runs)
        (self.out / "pilot-check.json").write_text(json.dumps({"go": False}))
        with self.assertRaisesRegex(SystemExit, "no passing pilot"):
            readiness(shard(201), self.out, self.runs)

    def test_large_run_allowed_when_ready(self):
        (self.runs / "T-01.md").write_text("Status: approved\nexpected_hours: 3.5\n")
        (self.out / "pilot-check.json").write_text(json.dumps({"go": True}))
        self.assertEqual(readiness(shard(201), self.out, self.runs), 3.5)


if __name__ == "__main__":
    unittest.main()
