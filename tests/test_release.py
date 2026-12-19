"""packaging/make_latest_json.py: the file the app's update check reads."""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "packaging" / "make_latest_json.py"
CHANGELOG = """# Changelog

## 1.2.0

- پشتیبان خودکار
- صفحهٔ آماده‌سازی

## 1.1.0

- برنامهٔ ویندوزی
"""


def run(tmp_path: Path, version: str = "1.2.0", signed: bool = True):
    installers = tmp_path / "installer"
    installers.mkdir(exist_ok=True)
    (installers / f"ChemStock_{version}_x64-setup.exe").write_bytes(b"MZ")
    if signed:
        (installers / f"ChemStock_{version}_x64-setup.exe.sig").write_text("c2ln\n")
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text(CHANGELOG, encoding="utf-8")
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--version",
            version,
            "--installer-dir",
            str(installers),
            "--changelog",
            str(changelog),
            "--repo",
            "h-shayeg/chemstock",
            "--out",
            str(tmp_path / "latest.json"),
            "--notes-out",
            str(tmp_path / "notes.md"),
        ],
        capture_output=True,
        text=True,
    )
    return result


def test_latest_json_points_to_the_signed_installer(tmp_path: Path) -> None:
    result = run(tmp_path)

    assert result.returncode == 0, result.stderr
    data = json.loads((tmp_path / "latest.json").read_text(encoding="utf-8"))
    assert data["version"] == "1.2.0"
    assert data["notes"] == "- پشتیبان خودکار\n- صفحهٔ آماده‌سازی"
    windows = data["platforms"]["windows-x86_64"]
    assert windows["signature"] == "c2ln"
    assert windows["url"] == (
        "https://github.com/h-shayeg/chemstock/releases/download/"
        "v1.2.0/ChemStock_1.2.0_x64-setup.exe"
    )
    assert data["pub_date"].endswith("Z")
    notes = (tmp_path / "notes.md").read_text(encoding="utf-8")
    assert notes == "- پشتیبان خودکار\n- صفحهٔ آماده‌سازی\n"


def test_a_version_without_changelog_section_is_refused(tmp_path: Path) -> None:
    result = run(tmp_path, version="9.9.9")

    assert result.returncode != 0
    assert "no section '## 9.9.9'" in result.stderr


def test_an_unsigned_installer_is_refused(tmp_path: Path) -> None:
    result = run(tmp_path, signed=False)

    assert result.returncode != 0
    assert "updater key" in result.stderr
    assert not (tmp_path / "latest.json").exists()
