import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "installer"))
import quickstart as qs
import bydguard as bg


class QuickStartTests(unittest.TestCase):
    def test_manifest_requires_independent_trust(self):
        with patch("builtins.input", return_value="NO"), patch.object(bg, "inspect_apk") as inspect:
            with self.assertRaises(bg.GuardError):
                qs.build_manifest("aapt", "apksigner")
            inspect.assert_not_called()

    def test_manifest_mismatch_does_not_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp) / "manifest.json"
            values = ["TRUSTED", str(Path(tmp) / "rescue.apk"), "test.publisher.rescue", "b"*64, "a"*64]
            observed = {"package": "test.publisher.rescue", "sha256": "c"*64, "signer_sha256": "a"*64}
            with patch("builtins.input", side_effect=values), patch.object(bg, "inspect_apk", return_value=observed), contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(bg.GuardError):
                    qs.build_manifest("aapt", "apksigner")
            self.assertFalse(destination.exists())

    def test_manifest_writes_matching_values_without_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            destination = root / "manifest.json"
            pairs = [{"package": f"test.publisher.{role}", "sha256": "b"*64, "signer_sha256": "a"*64} for role in bg.ROLES]
            inputs = ["TRUSTED"]
            for role, values in zip(bg.ROLES, pairs):
                inputs.extend([str(root / f"{role}.apk"), values["package"], values["sha256"], values["signer_sha256"]])
            inputs.append(str(destination))
            for exists in (False, True):
                with patch("builtins.input", side_effect=inputs), patch.object(bg, "inspect_apk", side_effect=pairs), contextlib.redirect_stdout(io.StringIO()):
                    if exists:
                        with self.assertRaises(FileExistsError):
                            qs.build_manifest("aapt", "apksigner")
                    else:
                        self.assertEqual(qs.build_manifest("aapt", "apksigner"), destination.resolve())
                self.assertEqual(bg.read_manifest(destination)["rescue"]["package"], "test.publisher.rescue")

    def test_rejects_no_authorized_device(self):
        with patch.object(bg, "adb_devices", return_value={"target": "unauthorized"}), patch("builtins.input") as inp, contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(bg.GuardError):
                qs.choose_serial("adb")
            inp.assert_not_called()

    def test_menu_install_needs_explicit_target_and_manifest(self):
        with patch("builtins.input", side_effect=["5", "target", "manifest.json", "0"]), \
             patch.object(bg, "adb_devices", return_value={"target": "device"}), \
             patch.object(bg, "require_device") as require, \
             patch.object(bg, "install") as install, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(qs.run_menu("adb", "aapt", "apksigner"), 0)
        require.assert_called_once_with("adb", "target")
        install.assert_called_once_with("adb", "target", Path("manifest.json").resolve(), "aapt", "apksigner")

    def test_default_route_is_adb_setup(self):
        with patch("builtins.input", side_effect=["", "0"]), patch.object(qs.setup, "run_setup") as setup, patch.object(qs.auto, "discover_tool", return_value="adb"), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(qs.run_menu("adb", "aapt", "apksigner"), 0)
        setup.assert_called_once_with("adb")

    def test_menu_firmware_check_offline(self):
        with tempfile.TemporaryDirectory() as tmp:
            package = Path(tmp) / "fixture.zip"
            package.write_bytes(b"synthetic fixture")
            inputs = ["9", str(package), "", "", "0"]
            with patch("builtins.input", side_effect=inputs), patch.object(bg, "run") as run, contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(qs.run_menu("adb", "aapt", "apksigner"), 0)
            run.assert_not_called()
            self.assertIn("observed-only", output.getvalue())
            self.assertIn('"firmware_operation": "blocked"', output.getvalue())
            self.assertEqual(package.read_bytes(), b"synthetic fixture")

    def test_menu_plan_default_read_only(self):
        with patch("builtins.input", side_effect=["1", "", "", "", "", "", "0"]), \
             patch.object(bg, "run") as run, contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(qs.run_menu("adb", "aapt", "apksigner"), 0)
        run.assert_not_called()
        self.assertIn("blocked-unverified", output.getvalue())


if __name__ == "__main__":
    unittest.main()
