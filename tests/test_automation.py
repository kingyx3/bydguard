import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "installer"))
import automation as auto
import bydguard as bg


def fake_release(role="strike"):
    repo, filename = auto.RELEASES[role]
    return {"draft": False, "prerelease": False, "tag_name": "v1.2.3", "assets": [{
        "name": filename, "state": "uploaded", "digest": "sha256:" + "a"*64, "size": 3,
        "browser_download_url": f"https://github.com/{repo}/releases/download/v1.2.3/{filename}"
    }]}


class AutomationTests(unittest.TestCase):
    def test_stable_exact_asset(self):
        for role in bg.ROLES:
            selected = auto.select_release(role, fake_release(role))
            self.assertEqual(selected["filename"], auto.RELEASES[role][1])
            self.assertEqual(selected["sha256"], "a"*64)

    def test_missing_release_digest_blocks(self):
        fake = fake_release()
        fake["assets"][0].pop("digest")
        with self.assertRaises(bg.GuardError):
            auto.select_release("strike", fake)

    def test_unexpected_release_url_blocks(self):
        fake = fake_release()
        fake["assets"][0]["browser_download_url"] = "https://example.com/Strike.apk"
        with self.assertRaises(bg.GuardError):
            auto.select_release("strike", fake)

    def test_duplicate_asset_blocks(self):
        fake = fake_release()
        fake["assets"] *= 2
        with self.assertRaises(bg.GuardError):
            auto.select_release("strike", fake)

    def test_redirect_allowlist(self):
        auto.safe_url("https://release-assets.githubusercontent.com/foo")
        for url in ("http://github.com/foo", "https://github.com.evil.test/foo", "https://user@github.com/foo", "https://github.com:444/foo"):
            with self.assertRaises(bg.GuardError):
                auto.safe_url(url)

    def test_download_mismatch_blocks(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(auto, "request", return_value=io.BytesIO(b"abc")):
            with self.assertRaises(bg.GuardError):
                auto.download_release(auto.select_release("strike", fake_release()), Path(tmp) / "Strike.apk")

    def test_download_success(self):
        import hashlib
        fake = fake_release()
        fake["assets"][0]["digest"] = "sha256:" + hashlib.sha256(b"abc").hexdigest()
        with tempfile.TemporaryDirectory() as tmp, patch.object(auto, "request", return_value=io.BytesIO(b"abc")):
            target = Path(tmp) / "Strike.apk"
            auto.download_release(auto.select_release("strike", fake), target)
            self.assertEqual(target.read_bytes(), b"abc")

    def test_pins_require_first_use_and_reject_change(self):
        entries = {role: {"package": f"test.publisher.{role}", "signer_sha256": "a"*64} for role in bg.ROLES}
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            state = Path(tmp)
            with patch("builtins.input", return_value="NO"):
                with self.assertRaises(bg.GuardError):
                    auto.verify_or_create_pins(state, entries)
            self.assertFalse((state / "official-signers.json").exists())
            with patch("builtins.input", return_value="TRUST"):
                auto.verify_or_create_pins(state, entries)
            with patch("builtins.input") as inp:
                auto.verify_or_create_pins(state, entries)
                inp.assert_not_called()
            entries["rescue"]["signer_sha256"] = "b"*64
            with self.assertRaises(bg.GuardError):
                auto.verify_or_create_pins(state, entries)

    def test_preflight_requires_64bit_arm(self):
        with patch.object(bg, "device_info", return_value={"abi":"armeabi-v7a"}), patch.object(bg, "run", return_value="30"), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(bg.GuardError):
                auto.check_strike_prerequisites("adb", "target")

    def test_no_authorized_device_blocks_before_download(self):
        with patch.object(auto, "require_tools"), patch.object(bg, "adb_devices", return_value={"car": "unauthorized"}), patch.object(auto, "prepare_official") as prepare:
            with self.assertRaises(bg.GuardError):
                auto.one_pass("adb", "aapt", "apksigner", Path("state"))
            prepare.assert_not_called()

    def test_personal_consent_before_download(self):
        with tempfile.TemporaryDirectory() as tmp, patch("builtins.input", return_value="NO"), patch.object(auto, "latest_release") as fetch, contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(bg.GuardError):
                auto.prepare_official(Path(tmp), "aapt", "apksigner")
            fetch.assert_not_called()

    def test_one_pass_order(self):
        with patch.object(auto, "require_tools"), patch.object(auto, "choose_authorized", return_value="target"), patch.object(auto, "check_strike_prerequisites"), patch.object(auto, "prepare_official", return_value=Path("manifest.json")), patch.object(bg, "install") as install:
            result = auto.one_pass("adb", "aapt", "apksigner", Path("state"))
            self.assertEqual(result, Path("manifest.json"))
            install.assert_called_once_with("adb", "target", Path("manifest.json"), "aapt", "apksigner", launch_apps=True)

    def test_launcher_is_normal_intent_only(self):
        with patch.object(bg, "require_device"), patch.object(bg, "run", return_value="Status: ok") as run, contextlib.redirect_stdout(io.StringIO()):
            bg.open_installed_app("adb", "target", "test.publisher.strike")
            run.assert_called_once_with("adb", "-s", "target", "shell", "am", "start", "-W", "-a",
                                        "android.intent.action.MAIN", "-c", "android.intent.category.LAUNCHER",
                                        "-p", "test.publisher.strike", timeout=30)

    def test_launcher_failure_is_manual_fallback(self):
        with patch.object(bg, "require_device"), patch.object(bg, "run", side_effect=bg.GuardError("failure")), contextlib.redirect_stdout(io.StringIO()) as output:
            bg.open_installed_app("adb", "target", "test.publisher.strike")
            self.assertIn("normal app icon", output.getvalue())

    def test_sdk_discovery_latest_stable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for version in ("9.0.0", "34.0.0", "35.0.0-rc"):
                folder = root / "build-tools" / version
                folder.mkdir(parents=True)
                (folder / "aapt").touch()
            self.assertEqual(Path(auto.discover_tool("aapt", "aapt", [root])).parent.name, "34.0.0")
            self.assertEqual(auto.discover_tool("aapt", "custom", [root]), "custom")


if __name__ == "__main__":
    unittest.main()
