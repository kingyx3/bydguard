# BYDGuard — start here

**Read this first:** BYDGuard desktop v0.3.0 is a development toolkit, not an ADB unlocking service. The Android Probe tests an ordinary APK installation. The default desktop wizard action is ADB Setup Assistant (option 10). It helps establish and verify an owner-authorized connection using standard Android tools, but cannot clear the BYD service gate. The optional desktop installer can install Strike ADB Rescue and Strike **only after the vehicle has authorized ADB**. No firmware downgrade, service-password generation or QR authorization bypass is implemented. Real-vehicle installation remains untested.

## Choose your starting point

| What you have | Start here | What you can achieve |
| --- | --- | --- |
| Just your BYD and a USB stick | [Part 1](#part-1-test-the-android-probe-optional) | Test whether your head unit accepts an APK |
| Legacy IMEI/password verification screen | [Part 2](#part-2-choose-your-authorization-route) | Establish supported authorization separately |
| New QR verification screen | [Part 2](#part-2-choose-your-authorization-route) | Establish supported authorization separately; stop if unavailable |
| An already-authorized ADB connection | [Part 3](#part-3-start-the-desktop-wizard) | Prepare, verify and install the two official apps |

You do **not** need to install the Probe in order to use the desktop wizard. Park your own vehicle, or obtain the owner's express consent before making any changes.

## Primary route: enable and verify ADB where supported

1. With the vehicle parked, install trusted [Android SDK Platform Tools](https://developer.android.com/tools/releases/platform-tools) on your own computer.
2. Download the latest successful installer artifact and launch the wizard. Press **Enter** for **10 — ADB Setup Assistant**.
3. Select the authorization screen you actually have. If it is the BYD factory-service QR/password, the assistant stops and identifies the missing manufacturer authorization. If standard Android developer debugging is available, follow the [ADB setup guide](docs/ADB-SETUP.md).
4. Verify the target is authorized. Close the connection and turn off debugging when not needed.

The ADB-only route does not require Strike, Android Build Tools, or a firmware package. No BYD service credential or firmware downgrade is included.

## Optional: install existing apps after authorized ADB (personal testing)

Once you have an authorized ADB connection, you no longer need to download the APKs, copy hashes, or create a manifest yourself:

1. Install Python 3.10+, Google's Android SDK Platform Tools and Build Tools once (see Part 3). The wizard looks in PATH, ANDROID_HOME, ANDROID_SDK_ROOT, and common Android Studio SDK locations; it does not silently install developer tools.
2. Download the latest successful **bydguard-installer** artifact from [Test Installer](https://github.com/kingyx3/bydguard/actions/workflows/installer.yml). Extract it and double-click **Start-BYDGuard.cmd** (Windows) or run `python3 installer/quickstart.py` (macOS/Linux).
3. Select **8** for the optional app installation mode. Select the existing authorized ADB target by number, or confirm the only target if just one is listed. The wizard checks basic Android 9+ and ARM64 prerequisites.
4. Review the [Strike EULA](https://github.com/UnrealSalty/Strike/blob/main/EULA.md) and [Rescue license](https://github.com/UnrealSalty/Strike-ADB-Rescue/blob/main/LICENSE). Type `PERSONAL` for your personal non-commercial use if you accept the terms. Strike already includes ADB recovery; Rescue is normally redundant when using Strike. This workflow prepares both as originally requested; do not activate overlapping recovery features.
5. The wizard fetches both official GitHub Releases, downloads the named APK assets, validates the release API SHA-256 and file size, verifies APK signatures using Android Build Tools, and generates a local manifest. At first use, review the package names and signing fingerprints and type `TRUST` only if you trust the official release accounts. Future runs check the locally stored signer baseline. This is trust on first use via the official publisher's authenticated release endpoints, not an independently certified publisher fingerprint. If you prefer independent fingerprints, use the original manual option 4.
6. After reviewing the connected vehicle and packages, type `INSTALL`. The wizard attempts to open the apps after installing them. Complete Rescue's setup on the screen, then type `READY` to install Strike. Finish Strike's setup on the vehicle. Confirm the vehicle is parked. This flow does not automate Android consent dialogs.
7. Following a normal restart, reconnect through supported authorization if necessary and choose **6**. The wizard can reuse the saved local manifest and check the packages and current ADB state. Test actual recovery and surveillance manually.

No GitHub account or token is required for the publisher's public release API. The program uses fixed upstream repository/asset names and HTTPS, blocks unexpected URLs and redirects, and refuses a missing digest, tampered download, or changed saved signer. If that occurs, stop and contact the publisher or use the independently verified manual flow. Downloaded APKs, manifest and first-use pins are saved in your user-home `.bydguard` folder, not the public repository. Builds do not bundle either proprietary app. Do not delete signer pins simply to bypass a mismatch. Live downloads and real-car installation have not been verified in CI.

**Commercial use:** the Strike publisher explicitly excludes commercial use under its EULA. This official-download mode is for personal testing only; obtain the publisher's permission before offering Strike-based paid services and review Rescue's license. BYDGuard itself remains independent.

## Part 1: Test the Android Probe (optional)

1. Sign into GitHub and open [Build Probe APK](https://github.com/kingyx3/bydguard/actions/workflows/build.yml).
2. Select the latest successful run on `main`. Under **Artifacts**, download `bydguard-probe-debug`. Extract the ZIP.
3. On a computer, copy `bydguard-probe-debug.apk` to a trusted USB drive (back up the drive first if it needs FAT32 formatting).
4. With the car parked, insert the drive in a data-capable USB port. In BYD's existing file manager or approved app installer, open the APK if the system allows it.
5. Launch BYDGuard Probe. **App launched successfully** means the test APK ran. Choose the observed authorization screen in the app and review the report.
6. If ordinary APK installation is rejected, stop. Do not change repair mode, flash firmware or guess service credentials. This result does not prevent desktop use if authorized ADB is available separately.

Keep your VIN, IMEI, ICCID, QR tokens, passwords and any sensitive screenshots private. The Probe does not itself enable ADB, change firmware or install Strike.

## Part 2: Choose your authorization route

| Head unit shows | Next step |
| --- | --- |
| IMEI/password field | Use your vehicle's manufacturer-supported verification with an authorized credential. |
| QR authorization | Use the supported manufacturer authorization channel. |
| Debugging is enabled and approved | Continue to Part 3. |
| Unknown screen or authorization fails | Stop and obtain supported authorization before attempting installation. |

For the Singapore Atto 2 with system version `13.1.33.2608010.1` and hardware `V02.E03.00.02.03`, the observed QR screen is recorded in our compatibility database. Firmware 2404 is a research lead only, **not an approved downgrade**. See [Firmware research](docs/FIRMWARE.md). No automatic firmware fallback is available. If the manufacturer supplies a recovery package, use menu option **9** to calculate its SHA-256 and compare it with independently authenticated metadata. See [recovery package sourcing](docs/FIRMWARE.md#recovery-package-sourcing-30-dec-2026). This does not authenticate the manufacturer's signature, establish compatibility or enable flashing.

## Part 3: Start the desktop wizard

### A. Download and prepare

- Install [Python 3](https://www.python.org/downloads/) (3.10 or later).
- Install [Android SDK Platform Tools](https://developer.android.com/tools/releases/platform-tools) and [Android SDK Build Tools](https://developer.android.com/tools/sdkmanager) using the official Android SDK setup. Build Tools supply `aapt` and `apksigner`; ensure Java is available. Add their directories to PATH, or use menu option 7 to enter their exact file paths for the current session.
- Open [Test Installer](https://github.com/kingyx3/bydguard/actions/workflows/installer.yml). Choose the newest successful run on `main`. Download **bydguard-installer** under Artifacts. Extract the entire ZIP to its own directory, not just a single Python file.

### B. Open the wizard

**Windows:** double-click `Start-BYDGuard.cmd` in the extracted folder. If Windows warns about a downloaded script, review its source and use the terminal command instead if preferred. There is no installer EXE and no need for administrator rights.

**Windows terminal alternative:**

```powershell
py -3 installer/quickstart.py
```

**macOS or Linux:** open Terminal from the extracted folder and run:

```sh
python3 installer/quickstart.py
```

The wizard presents this menu (use 10 for ADB setup, 8 for optional app installation, or the manual steps below):

```text
10. Recommended: ADB Setup Assistant (supported authorization only)
8. Optional: download official APKs and guide installation (personal use)
1. Check firmware / authorization plan (offline)
2. List ADB devices / check vehicle
3. Inspect a downloaded APK
4. Build a verified APK manifest
5. Install Rescue, then Strike (authorized ADB only)
6. Verify existing installation after a normal restart
7. Set Android SDK tool paths for this session
9. Inspect a local firmware recovery package (read-only)
0. Exit
```

### C. Check your car

- Choose **1**. The default fields describe the owner-reported SG Atto 2 profile. Replace every field that differs from your own Settings / Version Details. Select the actual observed authorization type. This step works without a connected car and never changes firmware.
- If the plan indicates QR or IMEI verification is required, complete supported authorization independently first. If that cannot be established, stop here.
- Connect to your authorized head unit over a supported private debugging transport and approve its Android debugging prompt on the car. Follow the [official Strike instructions](https://strikebyd.com/install).
- Choose **2**, identify your car by its exact ADB serial, and review the displayed model and Android information. An unauthorized/offline/missing target is not usable; stop and resolve the connection instead of installing anything.

### D. Prepare the official APKs

1. Download Strike ADB Rescue and Strike from the [official Strike download page](https://strikebyd.com/download). Store them in a private folder.
2. Obtain independently trusted package names, APK file SHA-256 values, and signing-certificate SHA-256 values from their publisher or an independently authenticated release. If these cannot be established, stop. The tool does not provide trusted publisher fingerprints itself.
3. Choose **3** to inspect either APK if useful. A valid signature and an observed checksum do not by themselves prove the identity of a publisher.
4. Choose **4** to prepare the JSON manifest interactively. When prompted, type `TRUSTED` only after verifying the source and expected values. For both apps, enter the exact local APK path, trusted package name, trusted file hash and trusted signing certificate hash. The wizard compares them with the actual APKs and refuses to save on a mismatch.
5. Save the new manifest as `manifest.json` in your private folder (not in the public repository). The folder must exist. An existing manifest will not be overwritten. For file prompts, enter or paste a full path; do not enter a URL.

### E. Install and configure

1. Choose **5** and explicitly select the authorized head unit. Confirm the car is parked and the shown target and packages are correct.
2. Select the saved manifest, or enter its full path.
3. The installer checks both APKs, then asks you to type `INSTALL` to begin. It installs Rescue first.
4. Open Rescue on the head unit and complete its [official setup](https://strikebyd.com/install/rescue) yourself. Return to the wizard and type `READY` to continue with Strike, or `STOP` to end the session without installing Strike.
5. Open Strike and follow its [official setup](https://strikebyd.com/install). No automatic permission grants or system modifications are made by BYDGuard.

### F. Test before relying on it

With the car stationary, check the original factory functions and both apps. Following the manufacturer's ordinary head-unit restart procedure, re-establish the authorized private connection if appropriate and choose **6** to check package presence and ADB connectivity. Repeat after normal shutdown and wake. Physically test parked surveillance, recording gaps and energy usage on your property. If any original function fails or fault warnings appear, stop and seek manufacturer assistance. Close the debugging connection and disable debugging when not needed.

The wizard does not prove that Rescue can restore ADB across restarts, OTA or factory resets; or that Strike can record while the vehicle is fully asleep. Do not promise those features to customers without exact-configuration testing.

## Troubleshooting

| What you see | What to do |
| --- | --- |
| No `Start-BYDGuard.cmd` in the ZIP | Open the newest successful Test Installer workflow run, not the older build artifact. |
| Python not found | Install Python 3.10+ and retry. Use `py -3` on Windows or `python3` on macOS/Linux. |
| SDK executable not found | Choose option 7; enter the trusted local executable paths without surrounding quotes. Windows: `adb.exe`, `aapt.exe`, `apksigner.bat`. |
| ADB not listed or unauthorized | Complete supported authorization and Android's approval prompt; do not attempt an authorization bypass. |
| APK hash/signature/package mismatch | Stop; verify the release with its publisher. Do not replace the expected hash just to make the check pass. |
| Android rejects installation | Check the official app's supported Android version, architecture, existing app version and signing certificate. Do not force the installation. |
| Rescue installed but Strike not installed | Check Rescue setup & app status before retrying with the verified manifest. BYDGuard does not auto-remove Rescue. |
| Probe fails to upgrade | Debug APKs from separate CI runs may have different signing keys; uninstall only the previous BYDGuard Probe normally and retry if appropriate. |
| ADB disappears after sleeping | Do not assume permanent access; follow the official Rescue troubleshooting or obtain supported authorization again. |

## For developers / commercial testing

The full command-line equivalent, manifest format, security checks, and acceptance tests are in the [detailed installer guide](docs/INSTALLER.md). See the [README](README.md) for the Android local build and exact supported scope. BYDGuard is not affiliated with BYD or Strike. No third-party APK, firmware or service license is bundled. All CI tests simulate device behavior; they do not establish vehicle compatibility.
