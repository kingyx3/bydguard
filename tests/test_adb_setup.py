import contextlib
import io
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "installer"))
import adb_setup as setup
import bydguard as bg


class SetupTests(unittest.TestCase):
    def test_private_endpoint_validation(self):
        self.assertEqual(setup.local_endpoint("192.168.1.2:37005"), "192.168.1.2:37005")
        for value in ("8.8.8.8:5555", "example.com:5555", "127.0.0.1:5555", "10.0.0.2",
                      "10.0.0.2:0", "10.0.0.2:65536", "10.0.0.2:12;cmd", "-s"):
            with self.subTest(value=value), self.assertRaises(bg.GuardError):
                setup.local_endpoint(value)

    def test_service_gate_never_runs_adb(self):
        with patch("builtins.input", return_value="2"), patch.object(bg, "run") as run, contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(setup.run_setup("adb"), 0)
            self.assertIn("supported initial access not established", out.getvalue())
        run.assert_not_called()

    def test_detects_unauthorized(self):
        with patch.object(bg, "adb_devices", return_value={"owner": "unauthorized"}):
            self.assertEqual(setup.diagnostics("adb")["status"], "approval-required")

    def test_pair_requires_confirmation(self):
        with patch("builtins.input", side_effect=["3", "192.168.1.2:1234", "NO"]), patch.object(setup, "pair") as pair, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(setup.run_setup("adb"), 0)
        pair.assert_not_called()

    def test_pair_does_not_take_code_as_argument(self):
        with patch("adb_setup.subprocess.run") as run:
            run.return_value.returncode = 0
            setup.pair("adb", "192.168.1.2:1234")
            run.assert_called_once_with(["adb", "pair", "192.168.1.2:1234"], check=False, timeout=120)

    def test_connection_verified_not_just_exit_code(self):
        with patch.object(bg, "run", return_value="connected"), patch.object(bg, "require_device", side_effect=bg.GuardError("unauthorized")):
            with self.assertRaises(bg.GuardError):
                setup.connect("adb", "192.168.1.2:1234")

    def test_connect_requires_confirmation(self):
        with patch("builtins.input", side_effect=["4", "192.168.1.2:1234", "NO"]), patch.object(setup, "connect") as connect, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(setup.run_setup("adb"), 0)
        connect.assert_not_called()

    def test_disconnect_only_listed_target(self):
        with patch.object(bg, "adb_devices", return_value={}), patch.object(bg, "run") as run:
            with self.assertRaises(bg.GuardError):
                setup.disconnect("adb", "192.168.1.2:1234")
        run.assert_not_called()

    def test_disconnect_is_not_disabling(self):
        with patch.object(bg, "adb_devices", side_effect=[{"192.168.1.2:1234": "device"}, {}]), patch.object(bg, "run") as run:
            self.assertIn("does not disable", setup.disconnect("adb", "192.168.1.2:1234"))
            run.assert_called_once_with("adb", "disconnect", "192.168.1.2:1234")


if __name__ == "__main__":
    unittest.main()
