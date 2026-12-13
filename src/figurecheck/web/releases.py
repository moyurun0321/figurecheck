"""A portable launcher has its own release cycle, independent of web deployments."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

from figurecheck import __version__, __build_timestamp__


WINDOWS = Path(__file__).with_name("static") / "windows"


@lru_cache(maxsize=1)
def windows_release() -> dict[str, str]:
    return json.loads((WINDOWS / "release.json").read_text(encoding="ascii"))


def release_info() -> bytes:
    return json.dumps({"version": __version__, "build": __build_timestamp__, "windows": windows_release()}).encode()


def download(checksum: bool = False) -> tuple[bytes, str, str]:
    manifest = windows_release()
    name = "FigureCheck-v" + manifest["version"] + ".exe"
    data = (WINDOWS / "FigureCheck.exe").read_bytes()
    digest = sha256(data).hexdigest()
    if manifest["sha256"] != digest:
        raise ValueError("The Windows file failed verification. Please use the web app for now.")
    if checksum:
        return f"{digest}  {name}\n".encode(), "text/plain; charset=utf-8", name + ".sha256.txt"
    return data, "application/octet-stream", name
