#!/usr/bin/env python3
"""Interactive front end to the existing BYDGuard installer; no unlock/flash."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import bydguard as bg
import automation as auto
import firmware_check as fw
import adb_setup as setup


def prompt(label: str, default: str | None = None) -> str:
    value = input(f"{label}" + (f" [{default}]" if default is not None else "") + ": ").strip()
    return value or (default if default is not None else "")


def local_path(label: str) -> Path:
    raw = prompt(label)
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in ("'", '"'):
        raw = raw[1:-1]
    if not raw:
        raise bg.GuardError("No path entered.")
    return Path(raw).expanduser().resolve()


def show(value: object) -> None:
    print(json.dumps(value, indent=2))


def build_manifest(aapt: str, apksigner: str) -> Path:
    print("Use the original APKs from https://strikebyd.com/download.")
    print("Obtain independently trusted package names, file hashes and signing certificate hashes first.")
    print("The inspected values alone do not establish publisher identity. Stop if you cannot verify them.")
    if prompt("Type TRUSTED if you have independently established the publisher values") != "TRUSTED":
        raise bg.GuardError("Cancelled; no manifest written.")
    manifest: dict = {}
    for role in bg.ROLES:
        print(f"\n{role.upper()} APK")
        path = local_path("Full path to the downloaded APK")
        checked = bg.inspect_apk(path, aapt, apksigner)
        print("Observed package and digests (compare with independently trusted publication):")
        show(checked)
        expected = {
            "package": bg.package_name(prompt("Trusted package name")),
            "sha256": bg.digest_value(prompt("Trusted file SHA-256")),
            "signer_sha256": bg.digest_value(prompt("Trusted signing certificate SHA-256")),
        }
        if checked != expected:
            raise bg.GuardError(f"{role}: mismatch; no manifest written.")
        manifest[role] = {"path": str(path), **expected}
    if manifest["rescue"]["package"] == manifest["strike"]["package"]:
        raise bg.GuardError("Rescue and Strike must be distinct packages; no manifest written.")
    destination = local_path("Save to a new private manifest.json path (outside the public repository)")
    if destination.suffix.lower() != ".json":
        raise bg.GuardError("Manifest path must end in .json.")
    # Never overwrite an existing file, including an existing manifest.
    with destination.open("x", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")
    return destination


def choose_serial(adb: str) -> str:
    devices = bg.adb_devices(adb)
    show(devices)
    if not any(state == "device" for state in devices.values()):
        raise bg.GuardError("No authorized online ADB target. Complete supported authorization first.")
    serial = prompt("Copy the exact serial of YOUR authorized vehicle from the output")
    bg.require_device(adb, serial)
    return serial


def run_menu(adb: str, aapt: str, apksigner: str, state: Path | None = None) -> int:
    print(f"\nBYDGuard Quick Start | installer {bg.VERSION}")
    print("Only for an owner-authorized, parked vehicle. This tool cannot unlock ADB or flash firmware.")
    print("HOW-TO.md contains setup and troubleshooting.")
    state = state if state is not None else Path.home() / ".bydguard"
    latest = state / "latest-manifest.json"
    last_manifest: Path | None = latest if latest.is_file() else None
    while True:
        print("\n10. Recommended: ADB Setup Assistant (supported authorization only)")
        print("8. Optional: download official APKs and guide installation (personal use)")
        print("1. Check firmware / authorization plan (offline)")
        print("2. List ADB devices / check vehicle")
        print("3. Inspect a downloaded APK")
        print("4. Build a verified APK manifest")
        print("5. Install Rescue, then Strike (authorized ADB only)")
        print("6. Verify existing installation after a normal restart")
        print("7. Set Android SDK tool paths for this session")
        print("9. Inspect a local firmware recovery package (read-only)")
        print("0. Exit")
        try:
            choice = prompt("Choose an option", "10")
            if choice == "0":
                return 0
            if choice == "10":
                adb = auto.discover_tool("adb", adb, auto.sdk_roots())
                setup.run_setup(adb)
            elif choice == "8":
                adb, aapt, apksigner = auto.discover_tools(adb, aapt, apksigner)
                last_manifest = auto.one_pass(adb, aapt, apksigner, state)
            elif choice == "1":
                print("Defaults describe the owner-reported Singapore Atto 2; replace them for any other vehicle.")
                model = prompt("Model", "Atto 2")
                region = prompt("Market/region", "SG")
                hardware = prompt("Full hardware version", "V02.E03.00.02.03")
                firmware = prompt("Full system firmware", "13.1.33.2608010.1")
                auth = prompt("Observed authorization (imei/qr/authorized/unknown)", "unknown").lower()
                if auth not in ("imei", "qr", "authorized", "unknown"):
                    raise bg.GuardError("Select one of the four listed authorization types.")
                show(bg.match_plan(model, region, hardware, firmware, auth))
            elif choice == "2":
                show(bg.device_info(adb, choose_serial(adb)))
            elif choice == "3":
                show(bg.inspect_apk(local_path("APK path"), aapt, apksigner))
            elif choice == "4":
                last_manifest = build_manifest(aapt, apksigner)
                print(f"Manifest saved privately to {last_manifest}")
            elif choice in ("5", "6"):
                serial = auto.choose_authorized(adb) if choice == "6" and last_manifest == latest else choose_serial(adb)
                if last_manifest is not None and prompt(f"Use saved manifest {last_manifest}? (y/n)", "y").lower() == "y":
                    manifest = last_manifest
                else:
                    manifest = local_path("Path to verified manifest.json")
                if choice == "5":
                    bg.install(adb, serial, manifest, aapt, apksigner)
                else:
                    bg.verify(adb, serial, manifest)
            elif choice == "9":
                print("Local file integrity only; no signature or vehicle compatibility verification.")
                path = local_path("Path to original recovery package")
                digest = prompt("Independently published SHA-256 (Enter if unknown)") or None
                size = prompt("Independently published size in bytes (Enter if unknown)")
                show(fw.inspect_package(path, digest, int(size) if size else None))
            elif choice == "7":
                adb = prompt("Path to adb (or command on PATH)", adb)
                aapt = prompt("Path to aapt (or command on PATH)", aapt)
                apksigner = prompt("Path to apksigner (or command on PATH)", apksigner)
            else:
                print("Choose a number from the menu.")
        except (bg.GuardError, OSError, ValueError) as exc:
            print(f"Stopped: {exc}")
            print("Check the HOW-TO before retrying. No bypass or firmware fallback will be attempted.")
        except (EOFError, KeyboardInterrupt):
            print("\nExiting. Review any partial installation on the vehicle before retrying.")
            return 1


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--adb", default="adb")
    p.add_argument("--aapt", default="aapt")
    p.add_argument("--apksigner", default="apksigner")
    args = p.parse_args()
    adb, aapt, apksigner = auto.discover_tools(args.adb, args.aapt, args.apksigner)
    print(f"Android tools: adb={adb}; aapt={aapt}; apksigner={apksigner}")
    return run_menu(adb, aapt, apksigner)


if __name__ == "__main__":
    raise SystemExit(main())
