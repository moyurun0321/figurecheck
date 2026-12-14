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


def test_database_migrations_do_not_contain_destructive_table_operations() -> None:
    migrations = ROOT / "supabase" / "migrations"
    forbidden = re.compile(
        r"\b(?:drop\s+table|truncate(?:\s+table)?|delete\s+from\s+public\.)\b",
        re.IGNORECASE,
    )
    for migration in migrations.glob("*.sql"):
        sql = migration.read_text(encoding="utf-8")
        # Removing the inherited table-clearing privilege is not a table operation.
        checked = re.sub(r"(?i)\brevoke\s+truncate\s*,\s*trigger\s*,\s*references\s+on\s+table\s+"
                         r"public\.figurecheck_projects\s+from\s+authenticated\s*;", "", sql)
        assert not forbidden.search(checked), f"Destructive database operation in {migration.name}"
    assert forbidden.search("truncate public.figurecheck_projects;")


def test_data_safety_policy_documents_recovery_and_compatibility() -> None:
    policy = (ROOT / "docs" / "DATA_SAFETY.md").read_text(encoding="utf-8")
    assert "stable project ID" in policy
    assert "recovery save" in policy
    assert "Old project schemas must remain readable" in policy

def test_online_launchers_match_checksums_and_both_mac_architectures():
    import hashlib
    from io import BytesIO
    import plistlib
    import struct
    from zipfile import ZipFile
    from figurecheck.web import releases

    for mac in (False, True):
        payload, _, name = releases.download(mac=mac)
        checksum, _, _ = releases.download(True, mac=mac)
        assert checksum.decode().strip() == hashlib.sha256(payload).hexdigest() + "  " + name
        if not mac:
            assert payload.startswith(b"MZ")
            continue
        with ZipFile(BytesIO(payload)) as package:
            assert package.testzip() is None
            path = "FigureCheck.app/Contents/"
            info = plistlib.loads(package.read(path + "Info.plist"))
            binary = package.getinfo(path + "MacOS/" + info["CFBundleExecutable"])
            assert binary.external_attr >> 16 & 0o111
            program = package.read(binary)
            assert struct.unpack_from(">II", program) == (0xcafebabe, 2)
            assert {struct.unpack_from(">I", program, offset)[0] for offset in (8, 28)} == {0x01000007, 0x0100000c}
