import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "installer"))
import firmware_check as fw


class FirmwareCheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "fixture.zip"
        self.content = b"synthetic recovery fixture" * 100000
        self.path.write_bytes(self.content)
        self.sha = hashlib.sha256(self.content).hexdigest()

    def test_observation_without_reference(self):
        result = fw.inspect_package(self.path)
        self.assertEqual(result["sha256"], self.sha)
        self.assertEqual(result["size_bytes"], len(self.content))
        self.assertEqual(result["integrity_status"], "observed-only")
        self.assertEqual(result["firmware_operation"], "blocked")
        self.assertEqual(result["manufacturer_signature"], "not-verified")
        self.assertEqual(self.path.read_bytes(), self.content)

    def test_match_does_not_authorize(self):
        result = fw.inspect_package(self.path, self.sha.upper(), len(self.content))
        self.assertEqual(result["integrity_status"], "supplied-metadata-matches")
        self.assertEqual(result["vehicle_compatibility"], "not-verified")
        self.assertEqual(result["firmware_operation"], "blocked")

    def test_partial_match(self):
        self.assertEqual(fw.inspect_package(self.path, self.sha)["integrity_status"],
                         "partial-metadata-match")

    def test_mismatch(self):
        for digest, size in [(self.sha, 1), ("0"*64, len(self.content))]:
            self.assertEqual(fw.inspect_package(self.path, digest, size)["integrity_status"], "mismatch")

    def test_rejects_bad_metadata(self):
        for digest, size in [("bad", None), (None, -1), (None, True)]:
            with self.assertRaises(fw.PackageCheckError):
                fw.inspect_package(self.path, digest, size)

    def test_rejects_missing_empty_directory(self):
        empty = self.path.with_name("empty.zip")
        empty.touch()
        for path in [empty, self.path.parent, self.path.with_name("missing.zip")]:
            with self.assertRaises(fw.PackageCheckError):
                fw.inspect_package(path)

    def test_cli_mismatch_nonzero(self):
        with patch("sys.argv", ["firmware_check", str(self.path), "--sha256", "0"*64]), patch("builtins.print"):
            self.assertEqual(fw.main(), 1)


if __name__ == "__main__":
    unittest.main()
