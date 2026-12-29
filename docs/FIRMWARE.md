# Firmware and authorization research — 29 Dec 2026

This document records **research leads, not flashing instructions**. No downgrade package has been approved, verified, hosted or tested by BYDGuard. Do not use an old build solely on the basis of a matching version prefix.

## Reference configuration

| Field | Value | Evidence |
|---|---|---|
| Vehicle | BYD Atto 2, Singapore | Owner report |
| System version | 13.1.33.2608010.1 | Owner version screenshot |
| Head unit hardware version | V02.E03.00.02.03 | Owner version screenshot |
| Authorization | QR service authorization | Owner observation |
| Authorized ADB | Not established | Owner observation |
| Supported downgrade and restoration | Not established | No verified evidence |

## Research candidates

| Build | What is documented | What is NOT established |
|---|---|---|
| 13.1.33.2404 | Community guides describe legacy developer verification on older global DiLink 3 configurations | Compatibility with this SG Atto 2, a manufacturer-approved upgrade/downgrade pair, and restoration to 2608 |
| 13.1.33.2511 | Older reference build in an Italian Atto 2 community report | Applicability to the reference hardware/region |
| 13.1.33.2606100.1 | Strike compatibility page includes an Atto 2 owner report of parked surveillance | IMEI verification, safe downgrade from 2608, authorization or Rescue behavior |
| 13.1.33.2608010.1 | Owner QR observation; separate Australian Seal owner reports similar screen | A universal QR authorization route and downgrade safety |

### Sources and limits

- [BYD Club Italia: Atto 2 community guide](https://byd-club-italia.github.io/byd-club-italia-guides/atto2.html) documents an older 2511/2404 scenario; it is not manufacturer approval for a different market or firmware.
- [DashArc Unlocker documentation](https://dasharc.app/en/unlocker) describes IMEI-derived verification on 13.1.32/13.1.33 families. This does not establish compatibility with the reference build or a QR method. DashArc is third-party software; we do not copy or redistribute it.
- [Open community issue on the same build in a different vehicle](https://github.com/DeBondor/byd-unlocking-guide/issues/3): reports QR authorization and ambiguous downgrade/restoration experience. Not proof for the reference Atto 2.
- [Strike compatibility](https://strikebyd.com/compatibility) has owner reports, not exhaustive certification.
- [BYD Atto 2 Asia-Pacific owner's manual](https://bydautomotive.com.au/brochures/BYD-ATTO-2-Owners-Handbook-2025.pdf) describes normal operation, cautions against modification/rooting, and recommends service support for failure.

## Gate before any firmware operation

A qualified manufacturer-authorized service provider must establish the exact model/hardware/region compatibility, signature and provenance of both firmware packages, documented authorization and supported restoration procedure. Update scope must be explicitly limited to infotainment with verified factory feature compatibility. A vehicle should not become a development fixture before a service provider confirms a supported recovery route.

**Current disposition: blocked.** There is no firmware flashing code, anti-rollback workaround, country-code manipulation, embedded service credential, QR replay, or password algorithm. Unknown configurations fail closed. The installer never edits vehicle-control or safety-related systems.

## Evidence to collect safely

Record only model, region, full non-unique software and hardware version, whether the authorization UI is password or QR, ordinary APK launch status, and the manufacturer/service provider's compatibility determination. Do not submit IMEI, ICCID, VIN, QR content, unlock credentials, firmware downloads, or screenshots containing them to a public issue.


## Recovery package sourcing (30 Dec 2026)

- **Manufacturer:** [BYD Singapore technical service](https://sg.byd.com/contact-us/) lists `bydservice.sg@byd.com` and +65 6715 3768. Request official availability of the exact full 2608 recovery build, manufacturer signature/provenance, trusted integrity metadata and an authorized restoration option. Ask whether the specific hardware and market support any older firmware. Do not assume that a dealer can provide downloadable files.
- **Community:** The BYD Club Italia guide documents a 2511/2404 scenario and references its firmware archive. Request clarification of original provenance, full build identifiers, and exact hardware/market compatibility from the maintainers. The archive is not an official source. Do not treat a community checksum or matching version prefix as manufacturer authorization.
- Neither an authenticated 2608 recovery package nor an approved earlier build for this exact Singapore configuration has been established.

## Offline recovery package integrity check

After receiving the original package from a supported source, choose **9** in the desktop wizard, or run the standalone checker (Python 3.10+, no SDK or vehicle required):

```sh
python installer/firmware_check.py /path/to/local-recovery-package.zip
```

If the manufacturer has supplied independently authenticated expected SHA-256 and size values, enter those in the wizard. The CLI also accepts `--sha256` and `--size` in bytes. The tool streams the local file without extracting, uploading, downloading or changing it. A mismatch returns exit code 1; a read/metadata error returns 2. Exit code 0 only indicates a completed observation or match with the supplied fields, not permission to install.

Even a complete match cannot establish manufacturer signature validity, firmware authenticity, model/region compatibility, safe downgrade eligibility or supported restoration. **Every report keeps firmware operations blocked.** Manufacturer confirmation and authorized servicing remain necessary. The package and any private service correspondence should stay outside the public repository.
