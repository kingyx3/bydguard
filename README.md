# BYDGuard

Independent Android infotainment compatibility experiments. Not affiliated with or endorsed by BYD.

## BYDGuard Probe — v0.1.0

A minimal, permission-free Android app to test whether a head unit accepts a normal APK and can launch it. It reads only standard Android build information: manufacturer, model, Android release/API, supported CPU ABIs, and build display ID. Nothing is collected remotely or written to vehicle systems. The optional **Copy report** action copies the displayed information to the clipboard so you can manually share it.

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
The first milestone is a clean USB-install/launch report. Further development is contingent on real-device testing and supported access to hardware. Do not use this app while driving; it is designed for a parked vehicle. No proprietary BYD SDK, credentials, or firmware are included.
