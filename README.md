# BYDGuard

Independent ADB setup and compatibility toolkit for owner-authorized Android infotainment testing. Not affiliated with or endorsed by BYD. The primary goal is supported ADB enablement and connection, not a duplicate sentry application.

## Start here

**[HOW TO USE BYDGuard — step-by-step guide](HOW-TO.md)**

- **Android Probe:** [Download the APK artifact from Build Probe APK](https://github.com/kingyx3/bydguard/actions/workflows/build.yml).
- **Desktop wizard:** [Download the latest successful Test Installer artifact](https://github.com/kingyx3/bydguard/actions/workflows/installer.yml). Extract `bydguard-installer`, then double-click `Start-BYDGuard.cmd` on Windows or run `python3 installer/quickstart.py` in Terminal on macOS/Linux. Python 3.10+ and Android SDK tools are required for installation.
- **Need ADB setup?** Press Enter in the wizard (option 10). See [ADB Setup Assistant](docs/ADB-SETUP.md). It distinguishes BYD service authorization from standard Android pairing and checks connection state.
- **Already authorized ADB?** Choose optional wizard option 8 for automatic SDK discovery, target selection, official APK downloads and manifest creation, guided installation, and verification. Personal/non-commercial testing only; review upstream licenses.
- **IMEI or QR authorization required?** Obtain supported authorization first. The wizard does not unlock ADB or downgrade firmware.

**[Validation status and outstanding hardware gates](docs/VALIDATION.md)**

## BYDGuard desktop v0.3.0 — experimental toolkit

| Component | Status |
| --- | --- |
| Android Probe + authorization assistant | Permission-free APK; reports build info and manually selected authorization type |
| ADB Setup Assistant (primary) | Standard owner-approved USB/wireless setup guidance, explicit local pairing and connectivity checks; BYD service authorization not implemented |
| Desktop Installer (optional) | Menu-driven desktop wizard and Python CLI: automatic official release downloads, local signer pins, firmware planning, explicit authorized-device checks, APK integrity/signature checks, Rescue then Strike installation, package verification |
| Legacy IMEI or QR verification | Guided supported authorization only; no unlock credentials or bypass |
| Firmware recovery package inspection | Offline SHA-256 and byte-size comparison; no signature or compatibility approval |
| Firmware downgrade | Blocked pending verified compatibility and supported restoration |
| Permanent ADB / parked surveillance | Not verified; requires real-car testing |

**Quick start:** read [Installer setup and test procedure](docs/INSTALLER.md) and [Firmware research and compatibility limits](docs/FIRMWARE.md). Get the installer source ZIP from the **Test Installer** workflow's `bydguard-installer` artifact after a successful run. For the Android APK use **Build Probe APK** as described below. No third-party APKs or firmware are bundled. For a manufacturer-provided recovery package, use wizard option **9** (read-only integrity report).

## BYDGuard Probe — v0.2.0

A minimal, permission-free Android app to test whether a head unit accepts a normal APK and can launch it. It reads only standard Android build information: manufacturer, model, Android release/API, supported CPU ABIs, and build display ID. Nothing is collected remotely or written to vehicle systems. The optional **Copy report** action copies the displayed information and the manually selected authorization type to the clipboard so you can review and manually share it. The new authorization assistant provides separate guidance for legacy IMEI/password, QR authorization, or already-authorized ADB; it cannot perform verification itself.

**It does not unlock ADB, change engineering settings, access cameras, record footage, or guarantee compatibility with any car.** This is the first installation feasibility experiment, not a commercial release.

### Download from GitHub Actions
1. Open the **Actions** tab and select **Build Probe APK**.
2. Open the latest successful run on the `main` branch.
3. Download the `bydguard-probe-debug` artifact, extract the ZIP, and find `bydguard-probe-debug.apk` and its SHA-256 checksum.
4. The APK is a debug-signed test build, not a production-signed release.

### USB installation experiment
- Park your own vehicle and keep the head unit on. Use a trusted USB data port, not a charge-only port.
- Back up any files before formatting a thumb drive as FAT32. Copy the APK to the drive.
- In the vehicle's existing File Manager or manufacturer-approved app installer, try opening the APK.
- If installation is allowed, launch **BYDGuard Probe**. The screen should say **App launched successfully**.
- Note the Android API and supported ABIs. Tap **Copy report** if you wish to copy the non-unique build information; review it before sharing.
- If the installer refuses, requires manufacturer authorization, shows a QR code, or doesn't recognize the APK, stop. Record the error without sharing the actual QR code, VIN, IMEI, ICCID, or other identifiers. Do not flash firmware, change repair mode, or attempt passwords.
- Uninstall the probe through normal Android application settings after testing if desired.

An accepted APK only establishes ordinary app installation, not camera access, privileged permissions or ADB availability.

### Local build
Requires Java 17, Android SDK platform 35, Android Build Tools 34.0.0, and Gradle 8.9. Build with:

```sh
gradle --no-daemon :app:assembleDebug :app:lintDebug
```

The debug APK is `app/build/outputs/apk/debug/app-debug.apk`.

The CI workflow verifies that the APK is signed and declares no Android permissions, then publishes it with a checksum. GitHub Actions uses a fresh debug signing key; builds aren't guaranteed to update an earlier installation in place. Uninstall the previous probe first if the signatures differ.

### Scope
The first milestone is a clean USB-install/launch report. The desktop installer is available for authorized ADB connections, but firmware changes and unlock mechanisms remain unverified. Further development is contingent on real-device testing and supported access to hardware. Do not use this app while driving; it is designed for a parked vehicle. No proprietary BYD SDK, credentials, or firmware are included.
