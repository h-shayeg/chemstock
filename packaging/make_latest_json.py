"""Write latest.json, what the app's update check reads from the newest release,
and the release notes, both from the version's section in CHANGELOG.md.

    python packaging/make_latest_json.py --version 1.2.0 \
        --installer-dir installer --changelog CHANGELOG.md \
        --repo h-shayeg/chemstock --out installer/latest.json \
        --notes-out installer/notes.md

The installer folder holds ChemStock_<version>_x64-setup.exe and its .sig, the
signature made with the updater key during the build. The app downloads the
installer from the release and refuses it unless that signature matches.
"""

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path


def changelog_section(changelog: str, version: str) -> str:
    """The lines under "## <version>", up to the next "## " heading."""
    lines = changelog.splitlines()
    try:
        start = next(
            i for i, line in enumerate(lines) if line.strip() == f"## {version}"
        )
    except StopIteration:
        raise SystemExit(f"CHANGELOG.md has no section '## {version}'") from None
    section = []
    for line in lines[start + 1 :]:
        if line.startswith("## "):
            break
        section.append(line)
    text = "\n".join(section).strip()
    if not text:
        raise SystemExit(f"The section '## {version}' in CHANGELOG.md is empty")
    return text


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
        "notes": notes,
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
    parser.add_argument("--version", required=True, help="e.g. 1.2.0 (no v)")
    parser.add_argument("--installer-dir", required=True, type=Path)
    parser.add_argument("--changelog", required=True, type=Path)
    parser.add_argument("--repo", required=True, help="owner/name on GitHub")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--notes-out", required=True, type=Path)
    args = parser.parse_args()
    notes = changelog_section(args.changelog.read_text(encoding="utf-8"), args.version)
    data = build(args.version, args.installer_dir, notes, args.repo)
    args.out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf-8")
    args.notes_out.write_text(notes + "\n", encoding="utf-8")
    print(f"Wrote {args.out} and {args.notes_out}")


if __name__ == "__main__":
    main()
