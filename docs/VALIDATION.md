# BYDGuard validation gates

The [desktop test workflow](https://github.com/kingyx3/bydguard/actions/workflows/installer.yml) checks the installer with simulated devices on Windows, Linux and macOS. The [official APK check workflow](https://github.com/kingyx3/bydguard/actions/workflows/upstream-check.yml) independently exercises the actual public release metadata, file download, hash and Android signature checks. It never executes, installs, modifies or redistributes upstream APKs, and it does not access a vehicle. Check the latest run for the result because releases can change. This is a first-use official release trust baseline, not independent publisher certification.

## Reference vehicle: Atto 2, Singapore
- Software: `13.1.33.2608010.1`
- Head unit hardware: `V02.E03.00.02.03`
- Owner-observed QR verification. No verified no-cost initial authorization or compatible downgrade/restore pair is recorded.
- [DashArc's unlocker](https://dasharc.app/en/unlocker) describes legacy IMEI verification, but its general firmware-family compatibility does not demonstrate support for this exact QR configuration.
- [Strike's QR authorization service](https://strikebyd.com/unlock) is a separate paid third-party service, not a manufacturer-authorized API that BYDGuard can call. Its current terms and compatibility/refund conditions apply. Do not pay without first confirming the specific car with the provider.
- [BYD Singapore contact](https://www.byd.com/sg/contact) is the authoritative route for requesting a supported infotainment service or recovery procedure. Never upload QR tokens, VIN, ICCID or IMEI to a public issue.

## Real-device acceptance checklist
1. Ordinary USB Probe installation and launch (optional, permission-free).
2. Supported, owner-authorized normal ADB connection; `devices` lists a usable target.
3. Android/ABI checks, official APK preparation, owner confirmation, install and package presence verification.
4. Complete app setup on the parked vehicle; check original infotainment functions and cameras. Verify ADB again after a normal restart and ordinary shutdown/wake.
5. Check actual parked surveillance and power consumption before relying on it.

No claim of permanent ADB recovery, parked surveillance reliability, or commercial readiness is made by passing CI alone. Downgrade is blocked unless a manufacturer-supported process and authentic, exactly compatible target/recovery packages are established. See [firmware research](FIRMWARE.md).
