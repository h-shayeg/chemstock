# Building the Windows installer

The installer is built by GitHub Actions
(`.github/workflows/windows-installer.yml`) on a Windows runner. Nobody needs a
Windows build machine. This folder holds the parts of that build.

| File | What it does |
|---|---|
| `chemstock-server.spec` | PyInstaller recipe: freezes the API and `chemstock.launcher` into `chemstock-server.exe` plus an `_internal` folder |
| `server_entry.py` | Entry point of the frozen program |
| `fetch-postgres.ps1` | Downloads EDB's portable PostgreSQL, checks its SHA-256, keeps only `bin`, `lib` and `share`, adds the Visual C++ runtime |
| `smoke_test.py` | Starts the server twice with a fresh data folder and checks login, CORS, clean stop and that no secret reaches a log |
| `build/` | Output (ignored by git) |

## What the workflow does

1. `pip install .` and PyInstaller freeze the server into `packaging/build/server/`.
2. `fetch-postgres.ps1` puts PostgreSQL into `packaging/build/postgres/`.
3. `smoke_test.py` runs the frozen server against that PostgreSQL.
4. Both folders move to `desktop/src-tauri/resources/`, and `npm run tauri build`
   builds the Tauri shell and the NSIS installer
   (`ChemStock_<version>_x64-setup.exe`).
5. The installer is kept as a workflow artifact for 14 days. On a `vX.Y.Z` tag it
   is also attached to a **draft** GitHub Release; publish it on GitHub after a
   look.

The workflow runs on version tags, by hand (Actions, "Windows installer", "Run
workflow"), and on pull requests that change the Windows build. Every other
pull request is covered by the normal CI, which also runs the launcher's
end-to-end test on Linux (`tests/test_launcher.py`).

## Get the installer

- From a pull request or a manual run: open the run on GitHub, "Artifacts",
  `chemstock-windows-installer` (a zip with the `.exe`).
- From a release: the release page's "Assets".

## Making a release

1. Raise `version` in `desktop/package.json` (the app's only version number) in a
   pull request and merge it.
2. Tag `main`: `git tag v0.2.0 && git push origin v0.2.0`.
3. Wait for the workflow, then publish the draft release on GitHub.

The workflow stops if the tag and `desktop/package.json` disagree.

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
cd desktop; npm ci; npm run tauri build
```

For working on the interface inside the Tauri window, `npm run tauri dev` in
`desktop/` uses the API from Docker (`docker compose up -d`) through Vite's
`/api` proxy when no built server is in `src-tauri/resources/`.

## App icons

`desktop/src-tauri/icons/` holds the caesium tile of `desktop/public/favicon.svg`
at the sizes Windows needs. To change it, make a 1024 x 1024 PNG and run
`npx tauri icon <file.png>` in `desktop/`, then keep only the files listed under
`bundle.icon` in `tauri.conf.json` (and `icon.png`).
