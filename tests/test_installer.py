import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "installer"))
import bydguard as bg


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.entries = {}
        for role in bg.ROLES:
            path = self.root / f"{role}.apk"
            path.write_bytes(role.encode())
            self.entries[role] = {
                "path": str(path), "package": f"test.publisher.{role}",
                "sha256": bg.sha256_file(path), "signer_sha256": "a" * 64,
            }
        self.manifest = self.root / "manifest.json"
        self.manifest.write_text(json.dumps(self.entries), encoding="utf-8")

    def test_known_profile_blocks_downgrade(self):
        plan = bg.match_plan("Atto 2", "SG", "V02.E03.00.02.03", "13.1.33.2608010.1", "unknown")
        self.assertEqual(plan["authorization"], "qr")
        self.assertEqual(plan["profile_status"], "exact-owner-observation")
        self.assertEqual(plan["downgrade_status"], "blocked-unverified")

    def test_unknown_hardware_is_not_supported(self):
        plan = bg.match_plan("Atto 2", "SG", "different", "13.1.33.2608010.1", "imei")
        self.assertEqual(plan["profile_status"], "unverified-configuration")
        self.assertEqual(plan["downgrade_status"], "blocked-unverified")
        self.assertEqual(plan["authorization"], "imei")

    def test_status_conflict(self):
        plan = bg.match_plan("Atto 2", "SG", "V02.E03.00.02.03", "13.1.33.2608010.1", "imei")
        self.assertTrue(plan["authorization_conflict"])

    def test_only_explicit_authorized_device(self):
        with patch.object(bg, "run", side_effect=[
            "List of devices attached\ntarget device product:x\nother unauthorized",
            "device",
        ]) as run:
            bg.require_device("adb", "target")
            run.assert_called_with("adb", "-s", "target", "get-state")

    def test_unauthorized_target_rejected(self):
        with patch.object(bg, "run", return_value="List of devices attached\ntarget unauthorized") as run:
            with self.assertRaises(bg.GuardError):
                bg.require_device("adb", "target")
            self.assertEqual(run.call_count, 1)

    def test_adb_options_rejected(self):
        with patch.object(bg, "run") as run:
            with self.assertRaises(bg.GuardError):
                bg.require_device("adb", "-s")
            run.assert_not_called()

    def test_manifest_rejects_same_packages(self):
        self.entries["strike"]["package"] = self.entries["rescue"]["package"]
        self.manifest.write_text(json.dumps(self.entries))
        with self.assertRaises(bg.GuardError):
            bg.read_manifest(self.manifest)

    def test_manifest_rejects_invalid_hash(self):
        self.entries["rescue"]["sha256"] = "nope"
        self.manifest.write_text(json.dumps(self.entries))
        with self.assertRaises(bg.GuardError):
            bg.read_manifest(self.manifest)

    def test_manifest_rejects_shell_package(self):
        self.entries["strike"]["package"] = "com.app;anything"
        self.manifest.write_text(json.dumps(self.entries))
        with self.assertRaises(bg.GuardError):
            bg.read_manifest(self.manifest)

    def test_inspect_apk(self):
        with patch.object(bg, "run", side_effect=[
            "Signer #1 certificate SHA-256 digest: " + "a" * 64,
            "package: name='test.publisher.rescue' versionCode='1'",
        ]):
            result = bg.inspect_apk(self.root / "rescue.apk", "aapt", "apksigner")
        self.assertEqual(result["package"], "test.publisher.rescue")
        self.assertEqual(result["sha256"], self.entries["rescue"]["sha256"])

    def test_tampered_apk_stops_before_any_install(self):
        with patch.object(bg, "inspect_apk", return_value={
            "package": self.entries["rescue"]["package"],
            "sha256": "b" * 64, "signer_sha256": "a" * 64,
        }), patch.object(bg, "install_package") as install:
            with self.assertRaises(bg.GuardError):
                bg.install("adb", "target", self.manifest, "aapt", "apksigner")
            install.assert_not_called()

    def test_signer_mismatch_stops_before_any_install(self):
        with patch.object(bg, "inspect_apk", return_value={
            "package": self.entries["rescue"]["package"],
            "sha256": self.entries["rescue"]["sha256"], "signer_sha256": "b" * 64,
        }), patch.object(bg, "install_package") as install:
            with self.assertRaises(bg.GuardError):
                bg.install("adb", "target", self.manifest, "aapt", "apksigner")
            install.assert_not_called()

    def test_order_and_confirmation(self):
        with patch.object(bg, "validate_manifest", return_value=self.entries), \
             patch.object(bg, "device_info", return_value={"model": "test"}), \
             patch.object(bg, "install_package") as install, \
             patch("builtins.input", side_effect=["INSTALL", "READY"]), \
             contextlib.redirect_stdout(io.StringIO()):
            bg.install("adb", "target", self.manifest, "aapt", "apksigner")
        self.assertEqual([c.args[2]["package"] for c in install.call_args_list],
                         [self.entries[r]["package"] for r in bg.ROLES])

    def test_cancel_does_not_install(self):
        with patch.object(bg, "validate_manifest", return_value=self.entries), \
             patch.object(bg, "device_info", return_value={}), \
             patch.object(bg, "install_package") as install, \
             patch("builtins.input", return_value="NO"), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(bg.GuardError):
                bg.install("adb", "target", self.manifest, "aapt", "apksigner")
            install.assert_not_called()

    def test_pause_after_rescue(self):
        with patch.object(bg, "validate_manifest", return_value=self.entries), \
             patch.object(bg, "device_info", return_value={}), \
             patch.object(bg, "install_package") as install, \
             patch("builtins.input", side_effect=["INSTALL", "STOP"]), \
             contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(bg.GuardError):
                bg.install("adb", "target", self.manifest, "aapt", "apksigner")
            install.assert_called_once_with("adb", "target", self.entries["rescue"])

    def test_failed_rescue_never_installs_strike(self):
        with patch.object(bg, "validate_manifest", return_value=self.entries), \
             patch.object(bg, "device_info", return_value={}), \
             patch.object(bg, "install_package", side_effect=bg.GuardError("failure")) as install, \
             patch("builtins.input", return_value="INSTALL"), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(bg.GuardError):
                bg.install("adb", "target", self.manifest, "aapt", "apksigner")
            install.assert_called_once()

    def test_install_failure_text_is_not_success(self):
        with patch.object(bg, "require_device"), patch.object(bg, "run", return_value="Failure [INSTALL_FAILED]"), \
             patch.object(bg, "verify_package") as verify:
            with self.assertRaises(bg.GuardError):
                bg.install_package("adb", "target", self.entries["rescue"])
            verify.assert_not_called()

    def test_no_unchecked_package_verification(self):
        with patch.object(bg, "require_device"), patch.object(bg, "run", return_value=""):
            with self.assertRaises(bg.GuardError):
                bg.verify_package("adb", "target", "test.publisher.rescue")


if __name__ == "__main__":
    unittest.main()
