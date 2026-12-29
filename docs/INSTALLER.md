# BYDGuard Installer v0.3.0

**Status: experimental; installs normal APKs only after authorized ADB is working.** Neither a universal ADB unlock nor a firmware downgrade tool. No real-vehicle install has been validated yet.

If you're new, start with [HOW-TO.md](../HOW-TO.md). The menu-driven wizard (`Start-BYDGuard.cmd` on Windows, or `python3 installer/quickstart.py` on macOS/Linux) provides an easy front end to these same operations. For personal testing, option 8 is the recommended automation: it finds local SDK tools and an existing authorized target, obtains official GitHub release assets, validates published digests and APK signatures, stores a first-use signer baseline with consent, creates a local manifest, and attempts to open both apps after installing them. See the HOW-TO for security, upstream license limits and fallback. The commands below are the advanced/manual equivalent.

## What you need

- A Windows, macOS, or Linux computer with Python 3.10+ (no third-party Python libraries).
- Google's [Android SDK Platform Tools](https://developer.android.com/tools/releases/platform-tools) and Android SDK Build Tools (use a current supported version from [Android Studio SDK Manager](https://developer.android.com/tools/sdkmanager)). Build Tools supply `aapt` and `apksigner`; the latter needs a working JDK.
- Your own parked vehicle or explicit owner authorization. The vehicle's existing supported verification must have successfully enabled ADB. Keep the car stationary and the head unit powered, on a trusted private connection.
- The **original APKs** from [Strike's official download page](https://strikebyd.com/download). Read [ADB Rescue's setup instructions](https://strikebyd.com/install/rescue) and [Strike's setup instructions](https://strikebyd.com/install).
- The APK's expected package name, file SHA-256, and signing-certificate SHA-256 from independently trusted publisher/release information. When the publisher does not publish an independent fingerprint, obtain it from the publisher or a known-good, independently authenticated release. A checksum of an untrusted download is not proof of authenticity.

Do not put VINs, IMEIs, ICCIDs, QR authorization tokens, passwords, APKs, or firmware images in this public repo. Use trusted tools installed locally, not downloaded executables that purport to unlock a car.

## 1. Compatibility plan (offline)

Download the **Test Installer** workflow's `bydguard-installer` artifact or clone the repository. From its root:

```sh
python installer/bydguard.py plan --model "Atto 2" --region SG --hardware V02.E03.00.02.03 --firmware 13.1.33.2608010.1
```

You can supply `--auth imei`, `--auth qr`, `--auth authorized` or `--auth unknown` to describe the observed screen/state. This is a manual report, not automatic detection from the firmware alone. The tool never asks for the IMEI, password or QR payload. A model/hardware/region/build mismatch means the configuration is unverified. The current database has one owner-observed QR profile; it contains no approved downgrade. See [firmware research](FIRMWARE.md).

### Legacy IMEI screen

Complete the vehicle's supported verification with an authorized credential. Normal app installation begins only after ADB is explicitly available and approved. BYDGuard does not generate BYD service passwords or enter them automatically.

### QR screen

Use the vehicle's supported authorization channel. BYDGuard does not generate, forward or try to bypass QR credentials. If authorization cannot be obtained, **stop**. No firmware fallback is executed.

## 2. Get an authorized connection

For any transport, use the vehicle's normal supported debugging and approval mechanism. If a manufacturer-supported ADB endpoint is already enabled, follow the official Strike instructions for a private connection. Confirm the connection/RSA prompt on the head unit yourself. Do not expose debugging to a public network.

Run:

```sh
python installer/bydguard.py devices
python installer/bydguard.py info --serial YOUR_AUTHORIZED_DEVICE_SERIAL
```

Replace the token with the exact target returned by the first command. If the target is absent, unauthorized, offline or in recovery/sideload mode, stop. The utility will not assume a device or discover network endpoints. The Android build display shown by ADB may not be the same as BYD's system version; use the version screen for the offline profile.

If SDK commands aren't on PATH, specify full tool paths **before** the subcommand, e.g.:

```powershell
python installer/bydguard.py --adb "C:\Android\platform-tools\adb.exe" devices
```

Use the corresponding `--aapt` and `--apksigner` options to specify the Build Tools executable/script (Windows: `aapt.exe` and `apksigner.bat`). On Windows, `py -3` can be used instead of `python` when needed.

## 3. Inspect and pin each APK

From your local directory, copy the two APKs into a location you control. Example:

```sh
python installer/bydguard.py inspect-apk "/path/to/Strike-ADB-Rescue.apk"
python installer/bydguard.py inspect-apk "/path/to/Strike.apk"
```

The output includes the package name, file hash, and certificate hash after Android's `apksigner verify` succeeds. Compare against independently trusted values. If you cannot establish the source and signer, don't install. BYDGuard has no built-in trusted certificate fingerprints because we have not verified them from the publisher.

Copy `installer/manifest.example.json` to a private directory outside the checkout, naming it `manifest.json`. Edit both entries with the official values and local APK paths (relative to the manifest or absolute). The sample is **intentionally invalid** until replaced; no defaults point to third-party files. The two package names must differ. Don't commit the filled-in manifest or APKs.

## 4. Install with explicit consent

```sh
python installer/bydguard.py install --serial YOUR_AUTHORIZED_DEVICE_SERIAL --manifest "/path/to/manifest.json"
```

The installer copies both APKs into a private temporary directory, validates both before making changes, verifies the selected target is in normal authorized ADB state, and shows the device details and verified packages. Type `INSTALL` only if the displayed target is correct and the car is parked. It installs Rescue, checks that its package exists, then pauses. Open Rescue and complete its official on-screen setup. Type `READY` when done to install Strike, or `STOP` to pause. Finish configuring Strike on the head unit.

Only standard `adb install -r` is used; it does not grant all permissions, root, change system apps, switch debugging on, or flash firmware. Android may refuse an update if the existing app has a different signing certificate or a newer version. It does not uninstall or override the existing package. A failed install or partial setup halts the process with a nonzero exit code. Inspect the target before retrying; no automatic rollback is attempted.

## 5. Test recovery manually

1. With the car parked, verify both apps open and their setup indicators are correct.
2. Record which factory functions work (navigation/GPS, reversing camera, climate UI, Bluetooth/audio, vehicle controls).
3. Follow the manufacturer's ordinary head-unit restart procedure; don't interrupt an update.
4. Restore the private connection if appropriate; run the verification command again:

```sh
python installer/bydguard.py verify --serial YOUR_AUTHORIZED_DEVICE_SERIAL --manifest "/path/to/manifest.json"
```

The command checks currently authorized ADB and package presence. It does **not** verify the app is running or that a subsequent restart will recover ADB. Manually inspect the Rescue status, then repeat after ordinary shutdown and wake. For parked surveillance, test on your own property after locking the car, review recording gaps and energy use, and comply with applicable privacy rules. Recheck factory functions. If anything unexpected occurs, stop using the software and seek manufacturer support. Do not drive with fault warnings.

After testing, close the debugging connection and disable debugging when it isn't needed. Keeping debugging enabled is a security tradeoff. App configuration, OTA, reset and vehicle sleep can change behavior; do not claim permanent access.

## Development and commercial use

```sh
python -m unittest discover -s tests -v
```

Unit tests are simulated; there is no vehicle, firmware, manufacturer service backend or actual APK involved in CI. No proprietary app or firmware is bundled, and no licensing, payment, remote authorization or recovery server exists. Before selling installations, obtain appropriate distribution/usage rights from third-party publishers, check warranty and privacy implications, secure the installer supply chain, and test each exact supported configuration. BYDGuard is independent and not affiliated with BYD or Strike.
