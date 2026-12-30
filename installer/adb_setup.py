#!/usr/bin/env python3
"""Guide owner-authorized ADB setup. Does not unlock BYD service authorization."""
from __future__ import annotations

import argparse
import ipaddress
import json
import re
import subprocess

import automation as auto
import bydguard as bg

PRIVATE_NETWORKS = tuple(ipaddress.ip_network(item) for item in
                         ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))


def local_endpoint(value: str) -> str:
    """Only a single, explicitly entered RFC1918 IPv4 endpoint; no discovery."""
    if not re.fullmatch(r"[0-9.]+:[0-9]{1,5}", value):
        raise bg.GuardError("Enter the private IPv4 address and exact port shown on YOUR head unit.")
    host, port_text = value.split(":")
    try:
        address = ipaddress.IPv4Address(host)
        port = int(port_text)
    except ValueError as exc:
        raise bg.GuardError("Invalid IPv4 endpoint.") from exc
    if not any(address in net for net in PRIVATE_NETWORKS) or not 1 <= port <= 65535:
        raise bg.GuardError("Only a private IPv4 endpoint and valid explicit port are accepted.")
    return f"{address}:{port}"


def diagnostics(adb: str) -> dict:
    devices = bg.adb_devices(adb)
    if any(state == "device" for state in devices.values()):
        status = "authorized-target-available"
    elif any(state == "unauthorized" for state in devices.values()):
        status = "approval-required"
    elif devices:
        status = "target-not-ready"
    else:
        status = "no-adb-target"
    return {
        "status": status,
        "devices": devices,
        "note": "A device listing is not proof of vehicle identity or secure network configuration.",
    }


def pair(adb: str, endpoint: str) -> None:
    endpoint = local_endpoint(endpoint)
    # Native platform-tools requests the owner-visible Android pairing code.
    # The code is never accepted as a command-line argument or saved by BYDGuard.
    try:
        result = subprocess.run([adb, "pair", endpoint], check=False, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise bg.GuardError("Pairing could not complete. Check official platform-tools and the pairing dialog.") from exc
    if result.returncode:
        raise bg.GuardError("Pairing failed. Stop and check the Android pairing dialog.")


def connect(adb: str, endpoint: str) -> dict:
    endpoint = local_endpoint(endpoint)
    # ADB can return exit code zero even when a connection failed: verify state.
    bg.run(adb, "connect", endpoint, timeout=20)
    bg.require_device(adb, endpoint)
    return {"status": "authorized-target-verified", "endpoint": endpoint}


def disconnect(adb: str, endpoint: str) -> str:
    endpoint = local_endpoint(endpoint)
    if endpoint not in bg.adb_devices(adb):
        raise bg.GuardError("Endpoint is not in the current local ADB device list.")
    bg.run(adb, "disconnect", endpoint)
    if endpoint in bg.adb_devices(adb):
        raise bg.GuardError("Endpoint remains listed; review debugging settings.")
    return "Disconnected this workstation. This does not disable debugging or revoke trusted keys."


def run_setup(adb: str) -> int:
    print("\nBYDGuard ADB Setup Assistant")
    print("Use only your own or expressly owner-authorized parked vehicle.")
    print("1. Check USB / existing ADB and owner-approval status")
    print("2. BYD factory-service password or QR screen (authorization still required)")
    print("3. Standard Android Wireless debugging (Android 11+, if the menu is available)")
    print("4. Connect to an already authorized local debugging endpoint")
    print("5. Disconnect this workstation from a listed local endpoint")
    print("0. Back")
    choice = input("Choose route [1]: ").strip() or "1"
    if choice == "0":
        return 0
    if choice == "2":
        print("BYD service authorization is different from Android wireless pairing.")
        print("Use the manufacturer-approved service route. No password generation,")
        print("QR interpretation, firmware rollback, or initial unlock is attempted.")
        print("Exact SG Atto 2 build 13.1.33.2608010.1: supported initial access not established.")
        return 0
    if choice == "1":
        print("Connect a trusted USB data cable if supported, and use the ordinary")
        print("developer debugging setting only if available. Accept only your own workstation.")
        print(json.dumps(diagnostics(adb), indent=2))
        print("If unauthorized, approve the visible prompt on the head unit, then recheck.")
        return 0
    if choice in ("3", "4"):
        print("Use a trusted private network. Do not expose debugging to the internet.")
        if choice == "3":
            print("Only if Android's standard Wireless debugging > Pair device with pairing code")
            print("screen is already available. A BYD service QR/password is NOT this screen.")
            pairing = local_endpoint(input("Pairing IPv4:port from that screen: ").strip())
            if input("Confirm owner authorization and parked vehicle; type PAIR: ").strip() != "PAIR":
                print("Cancelled. No pairing attempted.")
                return 0
            pair(adb, pairing)
            print("Now read the ordinary Wireless debugging connection endpoint; it may use a different port.")
        target = local_endpoint(input("Connection IPv4:port displayed by your head unit: ").strip())
        if input("Confirm this exact owner-authorized endpoint; type CONNECT: ").strip() != "CONNECT":
            print("Cancelled. No connection attempted.")
            return 0
        print(json.dumps(connect(adb, target), indent=2))
        print("When finished, disconnect and disable wireless debugging through the head unit's settings.")
        return 0
    if choice == "5":
        print(json.dumps(diagnostics(adb), indent=2))
        target = local_endpoint(input("Listed endpoint to disconnect: ").strip())
        if input("Type DISCONNECT to continue: ").strip() != "DISCONNECT":
            print("Cancelled.")
            return 0
        print(disconnect(adb, target))
        return 0
    raise bg.GuardError("Choose one of the listed routes.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adb", default="adb", help="Trusted official platform-tools adb path")
    args = parser.parse_args()
    adb = auto.discover_tool("adb", args.adb, auto.sdk_roots())
    try:
        return run_setup(adb)
    except (bg.GuardError, OSError, ValueError, EOFError, KeyboardInterrupt) as exc:
        print(f"Stopped: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
