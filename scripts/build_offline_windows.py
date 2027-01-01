"""Build a self-contained, versioned Windows folder. Never remove an existing release."""
from __future__ import annotations

import argparse
from hashlib import sha256
from importlib.metadata import PackageNotFoundError, distribution
import json
import os
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
APP = SRC / "figurecheck"
sys.path.insert(0, str(SRC))


def build(dest, title, batch, version):
    from PyInstaller.__main__ import run
    from figurecheck.core.validation import report

    work = ROOT / "build" / ("offline-" + batch)
    work.mkdir(parents=True, exist_ok=True)
    results = report(exports=True)
    if not all(c["passed"] for c in results["checks"]):
        raise SystemExit("Release checks failed.")
    checks = work / "validation.json"
    checks.write_text(json.dumps(results, allow_nan=False), encoding="utf8")
    numbers = tuple(map(int, version.split("."))) + (0,)
    info = work / "version.txt"
    info.write_text(f"""
VSVersionInfo(
 ffi=FixedFileInfo(filevers={numbers}, prodvers={numbers}, mask=0x3f, flags=0, OS=0x40004, fileType=0x1,
                   subtype=0, date=(0, 0)),
 kids=[StringFileInfo([StringTable('040904B0', [
   StringStruct('CompanyName','Moyuru Nakamori'), StringStruct('ProductName','FigureCheck Offline'),
   StringStruct('FileDescription','FigureCheck Offline ({batch})'), StringStruct('FileVersion','{version}'),
   StringStruct('OriginalFilename','{title}.exe'), StringStruct('ProductVersion','{version}')])]),
   VarFileInfo([VarStruct('Translation', [1033,1200])])])
""", encoding="utf8")
    assets = [(APP / "web/static", "figurecheck/web/static"), (APP / "ml/models", "figurecheck/ml/models"),
              (checks, "figurecheck/web")]
    # inspect.getsource() is part of the Python-export workflow in these modules.
    assets.extend((APP / "core" / f"{name}.py", "figurecheck/core")
                  for name in ("comparison","regression","models","statistics","fitting","processing","charts","data","plot_code"))
    args = [
        "--name", title, "--onedir", "--windowed", "--noupx", "--log-level", "WARN",
        "--specpath", str(work), "--distpath", str(dest), "--workpath", str(work / "cache"),
        "--paths", str(SRC), "--icon", str(APP / "web/static/favicon.png"), "--version-file", str(info),
        "--hidden-import", "matplotlib.backends.backend_pdf", "--hidden-import", "matplotlib.backends.backend_svg",
        "--hidden-import", "matplotlib.backends.backend_mixed",
        "--hidden-import", "sklearn.ensemble._forest", "--hidden-import", "sklearn.tree._tree",
        "--hidden-import", "sklearn.tree._classes", "--hidden-import", "openpyxl", "--hidden-import", "pandas.io.json",
    ]
    for name in ("PySide6", "PyQt6", "PyQt5", "IPython", "pytest", "tkinter", "psycopg", "psycopg_binary"):
        args.extend(["--exclude-module", name])
    for pkg in ("scikit-learn","pandas","numpy","scipy","matplotlib"):
        args.extend(["--copy-metadata",pkg])
    for path, target in assets:
        args.extend(["--add-data",f"{path}{os.pathsep}{target}"])
    run([*args, str(APP / "web/offline.py")])
    folder = dest / title
    if not (folder / (title+".exe")).is_file():
        raise SystemExit("No executable produced.")
    shutil.copyfile(ROOT / "docs" / "OFFLINE.md", folder / "Read me.txt")
    license_root = folder / "Notices"
    license_root.mkdir()
    for name in ("numpy", "scipy", "matplotlib", "pandas", "scikit-learn", "joblib", "openpyxl",
                 "pillow", "threadpoolctl", "kiwisolver", "cycler", "pyparsing", "python-dateutil",
                 "contourpy", "fonttools", "et-xmlfile", "six", "packaging", "pytz", "tzdata"):
        try:
            package = distribution(name)
        except PackageNotFoundError:
            if name in {"pytz", "tzdata"}:  # Optional depending on the pandas version.
                continue
            raise
        for file in package.files or ():
            if (".dist-info" in str(file) and file.name.upper().startswith(("LICENSE", "LICENCE", "COPYING", "NOTICE"))
                    and file.locate().is_file()):
                target = license_root / name / str(file).split(".dist-info/")[-1]
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(file.locate(), target)
    python_license = Path(sys.base_prefix) / "LICENSE.txt"
    if python_license.is_file():
        shutil.copyfile(python_license, license_root / "Python.txt")


def main():
    from figurecheck import __version__, __build_timestamp__
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", action="store_true", help="Archive a previously built and checked directory.")
    parser.add_argument("--revision", type=int, default=1, help="Use a new staging directory for each rebuild.")
    args = parser.parse_args()
    if sys.platform != "win32" or args.revision < 1:
        raise SystemExit("Use Windows and a positive revision.")
    os.environ["MPLBACKEND"] = "Agg"
    os.environ["PYTHONPATH"] = str(SRC)
    title = "FigureCheck Offline"
    batch = f"v{__version__}-{__build_timestamp__}-r{args.revision}"
    dest = ROOT / "output" / ("offline-" + batch)
    if args.archive:
        archive = dest / f"FigureCheck-Offline-{batch}.zip"
        if archive.exists() or not (dest / title / (title + ".exe")).is_file():
            raise SystemExit("The archive already exists or this build is missing.")
        shutil.make_archive(str(archive.with_suffix("")), "zip", root_dir=dest, base_dir=title)
        digest = sha256()
        with archive.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024*1024), b""):
                digest.update(chunk)
        checksum = f"{digest.hexdigest()}  {archive.name}\n"
        archive.with_suffix(".zip.sha256.txt").write_text(checksum, encoding="ascii")
        print(checksum)
    else:
        dest.mkdir(parents=True, exist_ok=False)
        build(dest, title, batch, __version__)
        print("Built", str((dest / title / (title+".exe")).relative_to(ROOT)))


if __name__ == "__main__":
    main()
