"""packaging/make_latest_json.py: the file the app's update check reads."""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "packaging" / "make_latest_json.py"


def run(tmp_path: Path, *, signed: bool = True) -> subprocess.CompletedProcess:
    installers = tmp_path / "installer"
    installers.mkdir()
    (installers / "ChemStock_0.2.0_x64-setup.exe").write_bytes(b"MZ")
    if signed:
        (installers / "ChemStock_0.2.0_x64-setup.exe.sig").write_text("c2lnbmF0dXJl\n")
    notes = tmp_path / "notes.md"
    notes.write_text("- پشتیبان خودکار\n- صفحهٔ آماده‌سازی\n", encoding="utf-8")
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--version",
            "0.2.0",
            "--installer-dir",
            str(installers),
            "--notes",
            str(notes),
            "--repo",
            "h-shayeg/chemstock",
            "--out",
            str(tmp_path / "latest.json"),
        ],
        capture_output=True,
        text=True,
    )


def test_latest_json_points_to_the_signed_installer(tmp_path: Path) -> None:
    result = run(tmp_path)

    assert result.returncode == 0, result.stderr
    data = json.loads((tmp_path / "latest.json").read_text(encoding="utf-8"))
    assert data["version"] == "0.2.0"
    assert data["notes"] == "- پشتیبان خودکار\n- صفحهٔ آماده‌سازی"
    windows = data["platforms"]["windows-x86_64"]
    assert windows["signature"] == "c2lnbmF0dXJl"
    assert windows["url"] == (
        "https://github.com/h-shayeg/chemstock/releases/download/"
        "v0.2.0/ChemStock_0.2.0_x64-setup.exe"
    )
    assert data["pub_date"].endswith("Z")


def test_an_unsigned_installer_is_refused(tmp_path: Path) -> None:
    result = run(tmp_path, signed=False)

    assert result.returncode != 0
    assert "updater key" in result.stderr
    assert not (tmp_path / "latest.json").exists()
