#!/usr/bin/env python3
"""BYDGuard Installer — owner-authorized, normal APK installation only."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

VERSION = "0.3.0"
PROFILE_PATH = Path(__file__).with_name("profiles.json")
PKG_RE = re.compile(r"[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+")
HEX_RE = re.compile(r"[a-fA-F0-9]{64}")
SERIAL_RE = re.compile(r"[A-Za-z0-9_:.%\-\[\]]+")
ROLES = ("rescue", "strike")


class GuardError(Exception):
    """An expected safety or operational failure."""


def run(*args: str, timeout: int = 30) -> str:
    try:
        result = subprocess.run(
            list(args), check=False, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout,
        )
    except FileNotFoundError as exc:
        raise GuardError(f"Tool not found: {args[0]}. See setup in the README.") from exc
    except subprocess.TimeoutExpired as exc:
        raise GuardError(f"Tool timed out: {args[0]}. Check the connection; do not retry blindly.") from exc
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise GuardError(f"{Path(args[0]).name} failed ({result.returncode}): {detail}")
    return result.stdout.strip()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def package_name(value: str) -> str:
    if not isinstance(value, str) or not PKG_RE.fullmatch(value):
        raise GuardError("Invalid Android package name.")
    return value


def digest_value(value: str) -> str:
    if not isinstance(value, str) or not HEX_RE.fullmatch(value):
        raise GuardError("Expected a 64-character hexadecimal SHA-256 digest.")
    return value.lower()


def inspect_apk(path: Path, aapt: str, apksigner: str) -> dict:
    if not path.is_file() or path.suffix.lower() != ".apk":
        raise GuardError("Select a local .apk file.")
    signature = run(apksigner, "verify", "--print-certs", str(path.resolve()), timeout=120)
    signers = re.findall(r"^Signer #\d+ certificate SHA-256 digest:\s*([a-fA-F0-9]{64})\s*$", signature, re.M)
    if len(signers) != 1:
        raise GuardError("Expected exactly one verified signer; multi-signer APKs are not supported.")
    badging = run(aapt, "dump", "badging", str(path.resolve()), timeout=120)
    match = re.search(r"^package:\s+name='([^']+)'", badging, re.M)
    if not match:
        raise GuardError("Could not read the APK package name.")
    return {
        "package": package_name(match.group(1)),
        "sha256": sha256_file(path),
        "signer_sha256": signers[0].lower(),
    }


def match_plan(model: str, region: str, hardware: str, firmware: str, auth: str) -> dict:
    data = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1:
        raise GuardError("Unsupported compatibility database schema.")
    fields = {"model": model, "region": region, "hardware": hardware, "firmware": firmware}
    profile = next((p for p in data["profiles"] if all(
        str(p.get(k, "")).casefold() == str(v).casefold() for k, v in fields.items()
    )), None)
    observed = auth if auth != "unknown" else (profile or {}).get("authorization", "unknown")
    routes = {
        "authorized": "Proceed to device and APK verification.",
        "imei": "Complete manufacturer-supported password verification on the head unit; then verify ADB.",
        "qr": "Complete manufacturer-supported QR authorization; then verify ADB.",
        "unknown": "Identify the authorization screen manually. Do not try arbitrary passwords.",
    }
    return {
        **fields, "authorization": observed,
        "profile_status": "exact-owner-observation" if profile else "unverified-configuration",
        "authorization_conflict": bool(profile and auth not in ("unknown", "authorized", profile["authorization"])),
        "next_step": routes[observed],
        "downgrade_status": "blocked-unverified",
        "research_note": (profile or {}).get("research_note", "No approved firmware downgrade is recorded."),
        "note": "No firmware flashing, credential generation, or authorization bypass is implemented.",
    }


def adb_devices(adb: str) -> dict[str, str]:
    result = {}
    for line in run(adb, "devices", "-l").splitlines():
        if not line.strip() or line.startswith("List of devices") or line.startswith("*"):
            continue
        fields = line.split()
        if len(fields) >= 2:
            result[fields[0]] = fields[1]
    return result


def require_device(adb: str, serial: str) -> None:
    if not SERIAL_RE.fullmatch(serial) or serial.startswith("-"):
        raise GuardError("Invalid device serial. Copy the exact target from the devices command.")
    status = adb_devices(adb).get(serial)
    if status != "device":
        raise GuardError(f"Target not authorized and online (state: {status or 'not listed'}).")
    if run(adb, "-s", serial, "get-state") != "device":
        raise GuardError("Target is not in normal authorized ADB device state.")


def device_info(adb: str, serial: str) -> dict:
    require_device(adb, serial)
    return {key: run(adb, "-s", serial, "shell", "getprop", prop) for key, prop in {
        "manufacturer": "ro.product.manufacturer",
        "model": "ro.product.model",
        "android": "ro.build.version.release",
        "build": "ro.build.display.id",
        "abi": "ro.product.cpu.abilist",
    }.items()}


def read_manifest(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise GuardError("Cannot read the APK manifest JSON.") from exc
    if not isinstance(data, dict) or set(data) != set(ROLES):
        raise GuardError("Manifest must contain exactly rescue and strike entries.")
    for role in ROLES:
        entry = data[role]
        if not isinstance(entry, dict) or set(entry) != {"path", "package", "sha256", "signer_sha256"}:
            raise GuardError(f"{role} entry must contain path, package, sha256, signer_sha256.")
        if not isinstance(entry["path"], str) or not entry["path"]:
            raise GuardError(f"{role} path must be a non-empty local APK path.")
        package_name(entry["package"])
        digest_value(entry["sha256"])
        digest_value(entry["signer_sha256"])
        entry["path"] = str((path.resolve().parent / entry["path"]).resolve())
    if data["rescue"]["package"] == data["strike"]["package"]:
        raise GuardError("Rescue and Strike must be distinct packages.")
    return data


def validate_manifest(manifest: dict, directory: Path, aapt: str, apksigner: str) -> dict:
    verified = {}
    for role in ROLES:
        entry = manifest[role]
        source = Path(entry["path"])
        if not source.is_file() or source.suffix.lower() != ".apk":
            raise GuardError(f"{role}: local APK missing or invalid.")
        # Copy to a private temporary directory and verify the bytes that will be installed.
        local = directory / f"{role}.apk"
        shutil.copyfile(source, local)
        checked = inspect_apk(local, aapt, apksigner)
        for key, observed in checked.items():
            expected = entry[key] if key == "package" else entry[key].lower()
            if observed != expected:
                raise GuardError(f"{role}: {key} mismatch; no APKs installed.")
        verified[role] = {**checked, "path": str(local)}
    return verified


def verify_package(adb: str, serial: str, package: str) -> None:
    require_device(adb, serial)
    output = run(adb, "-s", serial, "shell", "pm", "path", package_name(package))
    if not any(line.startswith("package:") and len(line) > 8 for line in output.splitlines()):
        raise GuardError(f"Package not found after installation: {package}")


def install_package(adb: str, serial: str, entry: dict) -> None:
    require_device(adb, serial)
    output = run(adb, "-s", serial, "install", "-r", entry["path"], timeout=180)
    if not any(line.strip() == "Success" for line in output.splitlines()):
        raise GuardError("ADB did not report installation success. Inspect the target manually.")
    verify_package(adb, serial, entry["package"])


def open_installed_app(adb: str, serial: str, package: str) -> None:
    """Best-effort ordinary launcher intent; never grant permissions or alter settings."""
    try:
        require_device(adb, serial)
        result = run(adb, "-s", serial, "shell", "am", "start", "-W", "-a",
                     "android.intent.action.MAIN", "-c", "android.intent.category.LAUNCHER",
                     "-p", package_name(package), timeout=30)
        if not re.search(r"^Status:\s*ok\s*$", result, re.M):
            print(f"Could not confirm {package} opened; use its normal app icon.")
        else:
            print(f"Opened {package}. Complete its own setup on the vehicle.")
    except GuardError:
        print(f"Could not open {package}; use its normal app icon if it is available.")


def install(adb: str, serial: str, manifest_path: Path, aapt: str, apksigner: str, *, launch_apps: bool = False) -> None:
    with tempfile.TemporaryDirectory(prefix="bydguard-") as cache:
        verified = validate_manifest(read_manifest(manifest_path), Path(cache), aapt, apksigner)
        print(json.dumps(device_info(adb, serial), indent=2))
        print("Verified APK bytes and signatures against your manifest:")
        for role in ROLES:
            print(f"  {role}: {verified[role]['package']}")
        print("Confirm you own or are authorized to service this parked vehicle, and obtained the APKs from their official publisher.")
        if input("Type INSTALL to proceed: ").strip() != "INSTALL":
            raise GuardError("Cancelled; no APKs installed.")
        install_package(adb, serial, verified["rescue"])
        if launch_apps:
            open_installed_app(adb, serial, verified["rescue"]["package"])
        print("Rescue package installed. Complete its official on-screen setup manually.")
        if input("Type READY after completing setup, or STOP to finish later: ").strip() != "READY":
            raise GuardError("Stopped after Rescue. Strike was not installed. Existing apps are not removed.")
        install_package(adb, serial, verified["strike"])
        if launch_apps:
            open_installed_app(adb, serial, verified["strike"]["package"])
        print("Both packages installed and package presence verified. Configure Strike on the car.")
        print("This is not proof of ADB recovery or surveillance. Follow the restart and parking test in the README.")


def verify(adb: str, serial: str, manifest_path: Path) -> None:
    manifest = read_manifest(manifest_path)
    print(json.dumps(device_info(adb, serial), indent=2))
    for role in ROLES:
        verify_package(adb, serial, manifest[role]["package"])
        print(f"{role}: package present")
    print("Authorized ADB and both package names are present now. Functionality and restart persistence are not verified automatically.")


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--version", action="version", version=VERSION)
    p.add_argument("--adb", default="adb", help="Path to official Android platform-tools adb")
    p.add_argument("--aapt", default="aapt", help="Path to Android build-tools aapt")
    p.add_argument("--apksigner", default="apksigner", help="Path to Android build-tools apksigner")
    subs = p.add_subparsers(dest="command", required=True)
    plan = subs.add_parser("plan", help="Offline, read-only compatibility plan; no downgrade")
    for name in ("model", "region", "hardware", "firmware"):
        plan.add_argument(f"--{name}", required=True)
    plan.add_argument("--auth", choices=("unknown", "imei", "qr", "authorized"), default="unknown")
    subs.add_parser("devices", help="List existing ADB targets; no network scanning")
    info = subs.add_parser("info", help="Read basic Android build properties")
    info.add_argument("--serial", required=True)
    apk = subs.add_parser("inspect-apk", help="Show package, file SHA-256 and verified signer SHA-256")
    apk.add_argument("apk", type=Path)
    for name in ("install", "verify"):
        cmd = subs.add_parser(name, help=f"{name.title()} Rescue and Strike on a pre-authorized target")
        cmd.add_argument("--serial", required=True)
        cmd.add_argument("--manifest", required=True, type=Path)
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "plan":
            print(json.dumps(match_plan(args.model, args.region, args.hardware, args.firmware, args.auth), indent=2))
        elif args.command == "devices":
            print(json.dumps(adb_devices(args.adb), indent=2))
        elif args.command == "info":
            print(json.dumps(device_info(args.adb, args.serial), indent=2))
        elif args.command == "inspect-apk":
            print(json.dumps(inspect_apk(args.apk, args.aapt, args.apksigner), indent=2))
        elif args.command == "install":
            install(args.adb, args.serial, args.manifest, args.aapt, args.apksigner)
        elif args.command == "verify":
            verify(args.adb, args.serial, args.manifest)
        return 0
    except (GuardError, OSError, ValueError, EOFError, KeyboardInterrupt) as exc:
        print(f"BYDGuard stopped: {exc or 'cancelled'}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
