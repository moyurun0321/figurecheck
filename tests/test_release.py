from __future__ import annotations

import re
from pathlib import Path

from figurecheck import __build_timestamp__, __version__


ROOT = Path(__file__).resolve().parents[1]


def test_release_metadata_is_valid_and_documented() -> None:
    assert re.fullmatch(r"\d+\.\d+\.\d+", __version__)
    assert re.fullmatch(r"\d{8}-\d{6}", __build_timestamp__)
    assert (ROOT / "README.md").read_text(encoding="utf-8").startswith(
        f"# FigureCheck v{__version__}"
    )


def test_windows_release_builder_includes_runtime_assets() -> None:
    build_script = (ROOT / "scripts" / "build_windows.ps1").read_text(encoding="utf-8")
    assert "src\\figurecheck\\ml\\models" in build_script
    assert '"--collect-all", "openpyxl"' in build_script
    assert "Compress-Archive" in build_script
    assert "Get-FileHash" in build_script


def test_signing_script_targets_the_current_version() -> None:
    signing_script = (ROOT / "scripts" / "sign_windows.ps1").read_text(encoding="utf-8")
    expected_path = "FigureCheck-v$($Matches[1])-windows"
    assert expected_path in signing_script
    assert "FigureCheck-v0.8.1-windows" not in signing_script
    assert "Refreshed signed archive" in signing_script
