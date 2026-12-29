#!/usr/bin/env python3
"""Offline, read-only integrity report for an owner-provided recovery package."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
from pathlib import Path


class PackageCheckError(ValueError):
    """The local package could not be inspected reliably."""


def inspect_package(path: Path, expected_sha256: str | None = None,
                    expected_size: int | None = None) -> dict:
    """Compare local bytes with supplied metadata, never authenticate or flash."""
    if expected_sha256 is not None and (
        not isinstance(expected_sha256, str) or
        not re.fullmatch(r"[a-fA-F0-9]{64}", expected_sha256)
    ):
        raise PackageCheckError("Expected SHA-256 must contain 64 hexadecimal characters.")
    if expected_size is not None and (
        type(expected_size) is not int or expected_size <= 0
    ):
        raise PackageCheckError("Expected size must be a positive byte count.")
    if not path.is_file():
        raise PackageCheckError("Select an existing local regular file, not a URL or directory.")
    with path.open("rb") as stream:
        initial = os.fstat(stream.fileno())
        if not stat.S_ISREG(initial.st_mode) or initial.st_size <= 0:
            raise PackageCheckError("Select a non-empty regular file.")
        digest = hashlib.sha256()
        size = 0
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
            size += len(chunk)
        final = os.fstat(stream.fileno())
    if size != initial.st_size or size != final.st_size or initial.st_mtime_ns != final.st_mtime_ns:
        raise PackageCheckError("The file changed during inspection; stop and obtain a stable copy.")
    sha = digest.hexdigest()
    sha_match = None if expected_sha256 is None else sha == expected_sha256.lower()
    size_match = None if expected_size is None else size == expected_size
    if sha_match is False or size_match is False:
        status = "mismatch"
    elif sha_match is True and size_match is True:
        status = "supplied-metadata-matches"
    elif sha_match is True or size_match is True:
        status = "partial-metadata-match"
    else:
        status = "observed-only"
    return {
        "filename": path.name,
        "size_bytes": size,
        "sha256": sha,
        "sha256_matches_supplied": sha_match,
        "size_matches_supplied": size_match,
        "integrity_status": status,
        "manufacturer_signature": "not-verified",
        "vehicle_compatibility": "not-verified",
        "firmware_operation": "blocked",
        "note": "A matching digest only compares bytes with the supplied value. "
                "Obtain that value independently from a trusted manufacturer source. "
                "This report does not validate a BYD signature or authorize installation.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path, help="Existing local recovery package")
    parser.add_argument("--sha256", help="Independently authenticated expected SHA-256")
    parser.add_argument("--size", type=int, help="Independently authenticated expected byte count")
    args = parser.parse_args()
    try:
        result = inspect_package(args.package, args.sha256, args.size)
    except (OSError, PackageCheckError) as exc:
        print(json.dumps({"error": str(exc), "firmware_operation": "blocked"}, indent=2))
        return 2
    print(json.dumps(result, indent=2))
    return 1 if result["integrity_status"] == "mismatch" else 0


if __name__ == "__main__":
    raise SystemExit(main())
