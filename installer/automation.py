"""Convenience workflow for personal use on an already authorized device."""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import Request, HTTPRedirectHandler, build_opener

import bydguard as bg

RELEASES = {
    "rescue": ("UnrealSalty/Strike-ADB-Rescue", "StrikeADBRescue.apk"),
    "strike": ("UnrealSalty/Strike", "Strike.apk"),
}
LICENSE_URLS = (
    "https://github.com/UnrealSalty/Strike/blob/main/EULA.md",
    "https://github.com/UnrealSalty/Strike-ADB-Rescue/blob/main/LICENSE",
)
HOSTS = {"api.github.com", "github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com"}
MAX_APK = 512 * 1024 * 1024
MAX_METADATA = 2 * 1024 * 1024


def sdk_roots() -> list[Path]:
    roots = [Path(os.environ[k]).expanduser() for k in ("ANDROID_HOME", "ANDROID_SDK_ROOT") if os.environ.get(k)]
    if sys.platform == "win32" and os.environ.get("LOCALAPPDATA"):
        roots.append(Path(os.environ["LOCALAPPDATA"]) / "Android" / "Sdk")
    roots += [Path.home() / "Library/Android/sdk", Path.home() / "Android/Sdk", Path.home() / "Android/sdk"]
    return list(dict.fromkeys(roots))


def discover_tool(name: str, current: str, roots: list[Path]) -> str:
    """Resolve trusted local SDK locations; explicit overrides always win."""
    if current != name:
        return current
    for root in roots:
        if name == "adb":
            candidates = [root / "platform-tools" / fn for fn in ("adb.exe", "adb")]
        else:
            directory = root / "build-tools"
            versions = []
            if directory.is_dir():
                versions = sorted(
                    (p for p in directory.iterdir() if p.is_dir() and re.fullmatch(r"\d+(?:\.\d+)+", p.name)),
                    key=lambda p: tuple(int(s) for s in p.name.split(".")),
                    reverse=True,
                )
            candidates = [version / fn for version in versions for fn in (f"{name}.exe", f"{name}.bat", name)]
        for candidate in candidates:
            if candidate.is_file():
                return str(candidate.resolve())
    return shutil.which(name) or current


def discover_tools(adb: str, aapt: str, apksigner: str) -> tuple[str, str, str]:
    roots = sdk_roots()
    return tuple(discover_tool(name, current, roots) for name, current in zip(("adb", "aapt", "apksigner"), (adb, aapt, apksigner)))


def require_tools(adb: str, aapt: str, apksigner: str) -> None:
    missing = [name for name, path in zip(("adb", "aapt", "apksigner"), (adb, aapt, apksigner))
               if not Path(path).is_file() and shutil.which(path) is None]
    if missing:
        raise bg.GuardError("Missing Android SDK tools: " + ", ".join(missing) + ". Install official tools or choose menu 7.")
    # Preflight Java/script launch as well as the actual tools.
    bg.run(adb, "version")
    bg.run(aapt, "version")
    bg.run(apksigner, "version")


def safe_url(url: str) -> None:
    try:
        parts = urlsplit(url)
        valid = (parts.scheme == "https" and parts.hostname in HOSTS and parts.port in (None, 443)
                 and parts.username is None and parts.password is None)
    except (ValueError, TypeError):
        valid = False
    if not valid:
        raise bg.GuardError("Unexpected release URL; refusing download.")


class RestrictedRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        safe_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def request(url: str, accept: str):
    safe_url(url)
    req = Request(url, headers={"Accept": accept, "User-Agent": "BYDGuard-Local-Installer/0.3"})
    # HTTPS validation remains enabled; redirects are restricted before following.
    return build_opener(RestrictedRedirect()).open(req, timeout=45)


def select_release(role: str, payload: dict) -> dict:
    repo, filename = RELEASES[role]
    if not isinstance(payload, dict) or payload.get("draft") is not False or payload.get("prerelease") is not False:
        raise bg.GuardError(f"{role}: not a stable published release.")
    tag = payload.get("tag_name")
    assets = payload.get("assets")
    if not isinstance(tag, str) or not re.fullmatch(r"[A-Za-z0-9._-]{1,100}", tag) or not isinstance(assets, list):
        raise bg.GuardError(f"{role}: invalid release metadata.")
    matches = [a for a in assets if isinstance(a, dict) and a.get("name") == filename and a.get("state") == "uploaded"]
    if len(matches) != 1:
        raise bg.GuardError(f"{role}: expected exactly one official APK asset named {filename}.")
    asset = matches[0]
    digest = asset.get("digest")
    size = asset.get("size")
    url = asset.get("browser_download_url")
    if not isinstance(digest, str) or not re.fullmatch(r"sha256:[A-Fa-f0-9]{64}", digest):
        raise bg.GuardError(f"{role}: release has no usable published SHA-256. Use the independently verified manual workflow.")
    if type(size) is not int or not 0 < size <= MAX_APK:
        raise bg.GuardError(f"{role}: invalid APK asset size.")
    # Do not accept arbitrary URLs, extra query parameters or non-official release paths.
    expected_url = f"https://github.com/{repo}/releases/download/{tag}/{filename}"
    if url != expected_url:
        raise bg.GuardError(f"{role}: unexpected official APK URL.")
    return {"role": role, "tag": tag, "url": url, "sha256": digest[7:].lower(), "size": size, "filename": filename}


def latest_release(role: str) -> dict:
    repo, _ = RELEASES[role]
    try:
        with request(f"https://api.github.com/repos/{repo}/releases/latest", "application/vnd.github+json") as response:
            raw = response.read(MAX_METADATA + 1)
        if len(raw) > MAX_METADATA:
            raise bg.GuardError("Release metadata exceeded size limit.")
        payload = json.loads(raw)
    except (URLError, OSError, ValueError) as exc:
        raise bg.GuardError(f"{role}: could not retrieve official GitHub release metadata.") from exc
    return select_release(role, payload)


def download_release(release: dict, destination: Path) -> None:
    # The caller obtains metadata through select_release(), never user-supplied URLs.
    try:
        with request(release["url"], "application/octet-stream") as response, destination.open("xb") as f:
            total = 0
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > release["size"] or total > MAX_APK:
                    raise bg.GuardError("Download exceeded declared size.")
                f.write(chunk)
        if total != release["size"] or bg.sha256_file(destination) != release["sha256"]:
            raise bg.GuardError("Official APK did not match published size/hash.")
    except (URLError, OSError) as exc:
        raise bg.GuardError("Official APK download failed.") from exc


def pins_from(entries: dict) -> dict:
    return {role: {"package": entries[role]["package"], "signer_sha256": entries[role]["signer_sha256"]} for role in bg.ROLES}


def verify_or_create_pins(state: Path, entries: dict) -> None:
    path = state / "official-signers.json"
    observed = pins_from(entries)
    if path.exists():
        try:
            trusted = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise bg.GuardError("Local signer pin file is unreadable; do not silently reset it.") from exc
        if trusted != observed:
            raise bg.GuardError("Official release package or signer changed from your saved baseline. Stop and verify with the publisher.")
        return
    print("First-use signer baseline from the authenticated official GitHub releases:")
    print(json.dumps(observed, indent=2))
    print("GitHub asset hashes and APK signatures have been checked. These certificates are not independently publisher-pinned by BYDGuard.")
    print("Only proceed if you trust these official release accounts. For independently verified fingerprints, use manual menu 4.")
    if input("Type TRUST to remember these package/certificate pairs: ").strip() != "TRUST":
        raise bg.GuardError("First-use trust declined; no signer pins saved.")
    with path.open("x", encoding="utf-8") as f:
        json.dump(observed, f, indent=2)


def save_latest_manifest(state: Path, entries: dict) -> Path:
    destination = state / "latest-manifest.json"
    with tempfile.NamedTemporaryFile(mode="w", dir=state, encoding="utf-8", delete=False, suffix=".json") as f:
        tmp = Path(f.name)
        json.dump(entries, f, indent=2)
        f.write("\n")
    try:
        os.replace(tmp, destination)
    finally:
        tmp.unlink(missing_ok=True)
    return destination


def prepare_official(state: Path, aapt: str, apksigner: str) -> Path:
    print("Official upstream releases only; personal/non-commercial testing only.")
    print("Review the app licenses before downloading:")
    for url in LICENSE_URLS:
        print(url)
    print("Strike already includes its own optional ADB recovery; Rescue is normally unnecessary with Strike.")
    print("This workflow intentionally prepares both as requested; do not enable overlapping recovery features.")
    if input("Type PERSONAL if you accept the publisher terms and want both apps for your personal vehicle: ").strip() != "PERSONAL":
        raise bg.GuardError("Cancelled; no official download requested.")
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    local = Path(tempfile.mkdtemp(prefix="release-", dir=state))
    try:
        entries = {}
        for role in bg.ROLES:
            release = latest_release(role)
            target = local / release["filename"]
            print(f"Downloading {role} {release['tag']} ({release['size']} bytes) from official GitHub release...")
            download_release(release, target)
            checked = bg.inspect_apk(target, aapt, apksigner)
            if checked["sha256"] != release["sha256"]:
                raise bg.GuardError("APK changed after download.")
            entries[role] = {"path": str(target), **checked}
        if entries["rescue"]["package"] == entries["strike"]["package"]:
            raise bg.GuardError("Official release packages unexpectedly match.")
        verify_or_create_pins(state, entries)
        manifest = save_latest_manifest(state, entries)
        print(f"Verified local APKs and manifest saved to {state}.")
        return manifest
    except BaseException:
        shutil.rmtree(local, ignore_errors=True)
        raise


def choose_authorized(adb: str) -> str:
    devices = bg.adb_devices(adb)
    authorized = [key for key, status in devices.items() if status == "device"]
    if not authorized:
        raise bg.GuardError("No authorized online ADB target. Complete supported verification first; no download or install was attempted.")
    print("Authorized targets:")
    for i, serial in enumerate(authorized, 1):
        print(f" {i}. {serial}")
    if len(authorized) == 1:
        selected = authorized[0]
        if input(f"Use this target ({selected})? [y/N]: ").strip().lower() != "y":
            raise bg.GuardError("Target selection cancelled.")
    else:
        choice = input("Enter target number: ").strip()
        if not choice.isdecimal() or not 1 <= int(choice) <= len(authorized):
            raise bg.GuardError("Invalid target selection.")
        selected = authorized[int(choice)-1]
    bg.require_device(adb, selected)
    return selected


def check_strike_prerequisites(adb: str, serial: str) -> None:
    info = bg.device_info(adb, serial)
    print(json.dumps(info, indent=2))
    sdk = bg.run(adb, "-s", serial, "shell", "getprop", "ro.build.version.sdk")
    abi = info.get("abi", "").split(",")
    if not sdk.isdecimal() or int(sdk) < 28 or "arm64-v8a" not in [s.strip() for s in abi]:
        raise bg.GuardError("Strike requires Android 9+ and 64-bit ARM. Target prerequisites are not established.")
    print("Basic Android prerequisites met; BYD camera/firmware compatibility is not established.")


def one_pass(adb: str, aapt: str, apksigner: str, state: Path) -> Path:
    require_tools(adb, aapt, apksigner)
    serial = choose_authorized(adb)
    check_strike_prerequisites(adb, serial)
    manifest = prepare_official(state, aapt, apksigner)
    # The existing installer revalidates both APKs and requires explicit owner/parked confirmation.
    bg.install(adb, serial, manifest, aapt, apksigner, launch_apps=True)
    return manifest
