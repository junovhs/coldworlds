import json
import tempfile
from pathlib import Path
import unittest

from src.blind_search import load_targets


class BlindManifestTests(unittest.TestCase):
    def load(self, targets):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / "manifest.json"
            p.write_text(json.dumps({"benchmark_sha256":"a"*64,"targets":targets}))
            return load_targets(p)

    def test_id_only_load(self):
        targets, digest = self.load([{"mission":"Kepler","archive_id":42}])
        self.assertEqual(targets,[("Kepler",42)])
        self.assertEqual(len(digest),64)

    def test_reject_ephemeris_input(self):
        with self.assertRaisesRegex(ValueError, "Unexpected field"):
            self.load([{"mission":"Kepler","archive_id":42,"period_days":100.}])

    def test_duplicate_is_error(self):
        with self.assertRaisesRegex(ValueError,"Duplicate target"):
            self.load(2 * [{"mission":"TESS","archive_id":42}])


if __name__ == "__main__":
    unittest.main()
