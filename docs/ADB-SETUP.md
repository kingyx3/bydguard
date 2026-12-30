# ADB Setup Assistant

BYDGuard focuses on supported debugging setup. It does not develop a sentry app or replace Strike.

## Prerequisites
- Python 3.10+ and trusted Google [Android SDK Platform Tools](https://developer.android.com/tools/releases/platform-tools).
- Park an owner-authorized vehicle. Never operate setup while driving.
- A supported debugging setting or manufacturer-approved authorization already needs to be available on the head unit. BYD's factory service QR or password is not standard Android wireless pairing.

Run the desktop wizard and press Enter (menu **10**) or run only the assistant:

```sh
python installer/adb_setup.py
```

Choose the route matching the UI you can see:

| Route | Action |
|---|---|
| 1 — USB or existing ADB | Use ordinary debugging settings where available, connect a trusted cable if supported, and check the local device list. If unauthorized, approve only your own computer on the car. |
| 2 — BYD service password or QR | Stop and obtain manufacturer-supported authorization. The tool does not generate, infer, replay or bypass codes. |
| 3 — Standard Android wireless pairing | Only if Android 11+ standard Wireless debugging > Pair device with pairing code is already accessible. Use the explicitly displayed private IPv4 endpoint; the official platform-tools command prompts for the owner-visible code. Enter it there, not in BYDGuard. Confirm the separate connection endpoint. |
| 4 — Existing authorized network endpoint | Enter the exact private IPv4 address and port shown on your own authorized head unit. Explicitly confirm connection. |
| 5 — Disconnect | Disconnect only a listed local network endpoint from this computer. Separately disable debugging and revoke unfamiliar authorizations using the head unit's supported controls. |

Android standard pairing documentation: https://developer.android.com/studio/run/device

The assistant does not download tools, scan networks, accept public addresses, guess ports or connect without confirmation. Pairing keys may be retained by Android platform-tools and the head unit; BYDGuard does not save the pairing code. Existing Android authorization is required. The device list may include unrelated devices: verify identity manually.

## Singapore Atto 2 current status

Firmware `13.1.33.2608010.1`, hardware `V02.E03.00.02.03`: owner reported the BYD service QR gate. No approved initial activation method has been validated for this configuration. Standard pairing is conditional on that separate feature being exposed by the firmware; it is not a route around service authorization.

## Limits

No initial OEM unlock, persistent debugging changes, ADB Rescue setup, vehicle-control modification, root access, or firmware flash is performed here. Disconnecting the workstation does not close the listener or revoke trusted keys. Do not leave wireless ADB accessible without verified access controls. Unit tests simulate platform-tools; no real car has been paired by this release.
