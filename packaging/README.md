# Building the Windows installer

The installer is built by GitHub Actions
(`.github/workflows/windows-installer.yml`) on a Windows runner. Nobody needs a
Windows build machine. This folder holds the parts of that build.

| File | What it does |
|---|---|
| `chemstock-server.spec` | PyInstaller recipe: freezes the API and `chemstock.launcher` into `chemstock-server.exe` plus an `_internal` folder |
| `server_entry.py` | Entry point of the frozen program |
| `fetch-postgres.ps1` | Downloads EDB's portable PostgreSQL, checks its SHA-256, keeps only `bin`, `lib` and `share`, adds the Visual C++ runtime |
| `smoke_test.py` | Starts the server twice with a fresh data folder and checks the progress steps, login, CORS, clean stop and that no secret reaches a log |
| `make_latest_json.py` | Writes `latest.json` for a release: version, notes, installer address and signature |
| `render_icons.py` | Renders the app and installer icons from their SVG sources |
| `build/` | Output (ignored by git) |

## What the workflow does

1. `pip install .` and PyInstaller freeze the server into `packaging/build/server/`.
2. `fetch-postgres.ps1` puts PostgreSQL into `packaging/build/postgres/`.
3. `smoke_test.py` runs the frozen server against that PostgreSQL.
4. Both folders move to `desktop/src-tauri/resources/`, and `npm run tauri build`
   builds the Tauri shell and the NSIS installer
   (`ChemStock_<version>_x64-setup.exe`), signed with the updater key
   (`.exe.sig`).
5. The installer is kept as a workflow artifact for 14 days. On a `vX.Y.Z` tag it
   also goes into a **draft** GitHub Release with `latest.json` and the notes
   from the version's section of `CHANGELOG.md`. Installed apps see the new
   version only after you publish the release on GitHub.

The workflow runs on version tags, by hand (Actions, "Windows installer", "Run
workflow"), and on pull requests that change the Windows build. Every other
pull request is covered by the normal CI, which also runs the launcher's
end-to-end test on Linux (`tests/test_launcher.py`).

## Get the installer

- From a pull request or a manual run: open the run on GitHub, "Artifacts",
  `chemstock-windows-installer` (a zip with the `.exe`).
- From a release: the release page's "Assets".

## Making a release

1. In a pull request: raise `version` in `pyproject.toml` (ChemStock's only
   version number, for the API and the app alike) and add a `## <version>`
   section to `CHANGELOG.md`, in Persian, one `- ` line per change. Merge it.
2. Tag `main`: `git tag v1.2.0 && git push origin v1.2.0`.
3. Wait for the workflow, look at the draft release, then press "Publish
   release". From then on, installed apps with internet offer the update.

The workflow stops if the tag and `pyproject.toml` disagree, or if
`CHANGELOG.md` has no section for the version. Version 1.0.0 was the API alone;
1.1.0 is the first with the Windows app.

## The updater key

Updates are signed with a key pair, so installed apps accept only installers
built by this project. Set it up once (WSL, in `desktop/`):

```bash
npx tauri signer generate -w ~/.tauri/chemstock-updater.key
```

It asks for a password; choose one and keep it. Then:

1. Put the public key (`~/.tauri/chemstock-updater.key.pub`) into
   `plugins.updater.pubkey` in `desktop/src-tauri/tauri.conf.json` and commit it.
2. Store the private key and its password as GitHub secrets:
   `gh secret set TAURI_SIGNING_PRIVATE_KEY < ~/.tauri/chemstock-updater.key`
   and `gh secret set TAURI_SIGNING_PRIVATE_KEY_PASSWORD` (it asks for the value).
3. **Back up** `~/.tauri/chemstock-updater.key` and its password somewhere safe,
   off the laptop. Without them no installed app can be updated again; it would
   need a manual reinstall.

The private key never goes into the repository. Without the secrets, the
Windows build stops (by design: unsigned updates would be refused anyway).

## Upgrading PostgreSQL

Change `POSTGRES_VERSION` in the workflow to another EDB binaries zip of the same
major version (17), for example `17.13-1`. The list is at
https://www.enterprisedb.com/download-postgresql-binaries. A new **major** version
needs a data upgrade (`pg_upgrade`) and is a separate piece of work.

## Trying the server without Windows

The launcher runs from source on Linux with PostgreSQL's programs installed:

```bash
python packaging/smoke_test.py --pg-bin /usr/lib/postgresql/17/bin
# or by hand (Ctrl+C stops it and PostgreSQL):
python -m chemstock.launcher --data-dir /tmp/chemstock-data \
    --pg-bin /usr/lib/postgresql/17/bin --port 8000
```

`initdb` refuses to run as root; use a normal user.

## Building on a Windows computer

Only for debugging the build; the workflow is the normal way. In PowerShell, at
the repository root, with Python 3.13, Node.js and Rust (`rustup`) installed:

```powershell
pip install . "pyinstaller>=6.11"
pyinstaller packaging/chemstock-server.spec --noconfirm --distpath packaging/build --workpath packaging/build/work
./packaging/fetch-postgres.ps1 -Version 17.12-4 -Destination packaging/build/postgres
python packaging/smoke_test.py --server packaging/build/server/chemstock-server.exe --pg-bin packaging/build/postgres/bin
New-Item -ItemType Directory -Force desktop/src-tauri/resources
Move-Item packaging/build/server, packaging/build/postgres desktop/src-tauri/resources/
cd desktop; npm ci
$env:TAURI_SIGNING_PRIVATE_KEY = Get-Content -Raw $HOME\.tauri\chemstock-updater.key
npm run tauri build
```

For working on the interface inside the Tauri window, `npm run tauri dev` in
`desktop/` uses the API from Docker (`docker compose up -d`) through Vite's
`/api` proxy when no built server is in `src-tauri/resources/`.

## Icons

Two SVG sources in `desktop/src-tauri/icons/source/`, chosen in step 3:

- `app.svg`: the raised caesium tile (Start menu, taskbar, window);
- `installer.svg`: the 3D glass flask with a download badge (the setup `.exe`,
  `bundle.windows.nsis.installerIcon`).

Their letters are outlines, so no font is needed. After changing one:

```bash
pip install cairosvg pillow
python packaging/render_icons.py
```

It writes the PNG files and the two `.ico` files (16 to 256 px, each size drawn
from the vector source).
