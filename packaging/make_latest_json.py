"""Write latest.json: what the app's update check reads from the newest release.

    python packaging/make_latest_json.py --version 0.2.0 \
        --installer-dir installer --notes desktop/release-notes.md \
        --repo h-shayeg/chemstock --out installer/latest.json

The installer folder holds ChemStock_<version>_x64-setup.exe and its .sig, the
signature made with the updater key during the build. The app downloads the
installer from the release and refuses it unless that signature matches.
"""

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path


def build(version: str, installer_dir: Path, notes: str, repo: str) -> dict:
    installers = sorted(installer_dir.glob(f"*_{version}_*-setup.exe"))
    if len(installers) != 1:
        found = [path.name for path in installer_dir.glob("*.exe")]
        raise SystemExit(f"Expected one installer for {version}, found {found}")
    installer = installers[0]
    signature = installer.with_name(installer.name + ".sig")
    if not signature.is_file():
        raise SystemExit(f"{signature.name} is missing: was the updater key set?")
    return {
        "version": version,
        "notes": notes.strip(),
        "pub_date": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "platforms": {
            "windows-x86_64": {
                "signature": signature.read_text(encoding="utf-8").strip(),
                "url": f"https://github.com/{repo}/releases/download/"
                f"v{version}/{installer.name}",
            }
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--version", required=True, help="e.g. 0.2.0 (no v)")
    parser.add_argument("--installer-dir", required=True, type=Path)
    parser.add_argument("--notes", required=True, type=Path)
    parser.add_argument("--repo", required=True, help="owner/name on GitHub")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    data = build(
        args.version,
        args.installer_dir,
        args.notes.read_text(encoding="utf-8"),
        args.repo,
    )
    args.out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf-8")
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
