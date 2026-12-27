"""A portable launcher has its own release cycle, independent of web deployments."""
from functools import lru_cache
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from urllib.parse import urlsplit

from figurecheck import __version__, __build_timestamp__


WINDOWS = Path(__file__).with_name("static") / "windows"
MAC = WINDOWS.parent / "macos"


@lru_cache(maxsize=1)
def windows_release() -> dict[str, str]:
    return json.loads((WINDOWS / "release.json").read_text(encoding="ascii"))


@lru_cache(maxsize=1)
def mac_release() -> dict[str, str]:
    return json.loads((MAC / "release.json").read_text(encoding="ascii"))


def offline_release() -> dict[str, str] | None:
    """Publish an offline package independently of the much smaller online launcher."""
    if os.getenv("FIGURECHECK_OFFLINE") == "1":
        return None
    url = os.getenv("FIGURECHECK_OFFLINE_WINDOWS_URL", "").strip()
    checksum = os.getenv("FIGURECHECK_OFFLINE_WINDOWS_SHA256", "").strip().lower()
    if not re.fullmatch(r"[0-9a-f]{64}", checksum):
        return None
    # This manifest is public: never publish credentials or a signed query string.
    if not re.fullmatch(r"https://[A-Za-z0-9.-]+/[A-Za-z0-9._~/-]+\.zip", url):
        return None
    parsed = urlsplit(url)
    if not parsed.hostname or not all(re.fullmatch(r"[A-Za-z0-9-]+", part) for part in parsed.hostname.split(".")):
        return None
    info = {"url": url, "sha256": checksum}
    version = os.getenv("FIGURECHECK_OFFLINE_WINDOWS_VERSION", "").strip()
    if not version:
        package = re.search(r"/FigureCheck-Offline-v(\d+\.\d+\.\d+)(?:-[0-9-]+-r\d+)?\.zip$", url)
        version = package[1] if package else ""
    if re.fullmatch(r"[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}", version):
        info["version"] = version
    return info


def release_info() -> bytes:
    data = {"version": __version__, "build": __build_timestamp__, "windows": windows_release(),
            "mac": {"type": "web", "url": "https://figurecheck.app/app", "version": __version__}}
    if package := offline_release():
        data["offline_windows"] = package
    return json.dumps(data).encode()


def download(checksum: bool = False, *, mac: bool = False) -> tuple[bytes, str, str]:
    manifest = mac_release() if mac else windows_release()
    name = "FigureCheck-v" + manifest["version"] + ("-mac.zip" if mac else ".exe")
    data = (MAC / "FigureCheck.zip" if mac else WINDOWS / "FigureCheck.exe").read_bytes()
    digest = sha256(data).hexdigest()
    if manifest["sha256"] != digest:
        raise ValueError("The launcher failed verification. Please use the web app for now.")
    if checksum:
        return f"{digest}  {name}\n".encode(), "text/plain; charset=utf-8", name + ".sha256.txt"
    return data, "application/zip" if mac else "application/octet-stream", name
