"""Build the online Mac launcher on any host with Go and Pillow. Not Apple notarized."""
from __future__ import annotations

import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import plistlib
import shutil
import struct
import subprocess
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from figurecheck import __build_timestamp__, __version__  # noqa: E402


def universal(parts: list[bytes]) -> bytes:
    """Pack intact Mach-O slices on 16 KiB boundaries and keep per-slice signatures intact."""
    fat = bytearray(struct.pack(">II", 0xCAFEBABE, len(parts)) + bytes(20 * len(parts)))
    for index, (image, arch) in enumerate(zip(parts, (0x01000007, 0x0100000C), strict=True)):
        magic, cpu, subtype, kind = struct.unpack_from("<IIII", image)
        if (magic, cpu, kind) != (0xFEEDFACF, arch, 2):
            raise ValueError("Expected a 64-bit macOS executable for each target.")
        fat.extend(bytes(-len(fat) % 16384))
        struct.pack_into(">IIIII", fat, 8 + 20 * index, cpu, subtype, len(fat), len(image), 14)
        fat.extend(image)
    return bytes(fat)


def write_app(target: Path, program: bytes) -> None:
    info = {
        "CFBundleExecutable": "FigureCheck", "CFBundleName": "FigureCheck", "CFBundlePackageType": "APPL",
        "CFBundleIdentifier": "app.figurecheck.launcher", "CFBundleIconFile": "FigureCheck.icns",
        "CFBundleVersion": __version__, "CFBundleShortVersionString": __version__,
        "LSMinimumSystemVersion": "13.0", "LSUIElement": True,
    }
    icon = BytesIO()
    with Image.open(ROOT / "src/figurecheck/web/static/favicon.png") as image:
        image.save(icon, format="ICNS")
    with ZipFile(target, "w") as output:
        for name, data, mode in (("MacOS/FigureCheck", program, 0o755),
                                 ("Info.plist", plistlib.dumps(info), 0o644),
                                 ("Resources/FigureCheck.icns", icon.getvalue(), 0o644)):
            entry = ZipInfo("FigureCheck.app/Contents/" + name)
            entry.create_system = 3
            entry.external_attr = (0o100000 | mode) << 16
            output.writestr(entry, data, compress_type=ZIP_DEFLATED)
    with ZipFile(target) as archive:
        if archive.testzip() or archive.read("FigureCheck.app/Contents/MacOS/FigureCheck") != program:
            raise ValueError("The Mac archive failed its integrity check.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--go", default="go")
    parser.add_argument("--publish-assets", action="store_true")
    args = parser.parse_args()
    dest = ROOT / "output" / ("online-" + __version__)
    dest.mkdir(exist_ok=True, parents=True)
    images = []
    for arch in ("amd64", "arm64"):
        path = dest / ("FigureCheck-" + arch)
        env = {**os.environ, "GOOS": "darwin", "GOARCH": arch, "CGO_ENABLED": "0", "GOTOOLCHAIN": "local"}
        subprocess.run([args.go, "build", "-trimpath", "-buildvcs=false",
                        "-ldflags", "-s -w -buildid= -X main.version=" + __version__, "-o", str(path),
                        str(ROOT / "scripts/macos/FigureCheck.go")], env=env, check=True)
        data = path.read_bytes()
        if b"https://figurecheck.app/app?mac=" not in data or __version__.encode() not in data:
            raise ValueError("Missing official workspace or release version.")
        images.append(data)
    target = dest / f"FigureCheck-v{__version__}-mac.zip"
    write_app(target, universal(images))
    digest = sha256(target.read_bytes()).hexdigest()
    checksum = f"{digest}  {target.name}\n"
    target.with_suffix(".zip.sha256.txt").write_text(checksum, encoding="ascii")
    if args.publish_assets:
        web = ROOT / "src/figurecheck/web/static/macos"
        web.mkdir(exist_ok=True)
        shutil.copyfile(target, web / "FigureCheck.zip")
        manifest = {"version": __version__, "build": __build_timestamp__, "sha256": digest}
        (web / "release.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="ascii")
    print(checksum)


if __name__ == "__main__":
    main()
