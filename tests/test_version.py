"""ChemStock has one version number, in pyproject.toml, for the API, the
interface (which asks /health) and the Windows app (the build passes it on)."""

import tomllib
from pathlib import Path

from chemstock.main import app

ROOT = Path(__file__).resolve().parent.parent


def test_the_api_reports_the_version_from_pyproject() -> None:
    with open(ROOT / "pyproject.toml", "rb") as file:
        expected = tomllib.load(file)["project"]["version"]

    assert app.version == expected


def test_no_other_file_sets_a_version() -> None:
    package = (ROOT / "desktop" / "package.json").read_text(encoding="utf-8")
    tauri = (ROOT / "desktop" / "src-tauri" / "tauri.conf.json").read_text(
        encoding="utf-8"
    )

    assert '"version"' not in package
    assert '"version"' not in tauri
