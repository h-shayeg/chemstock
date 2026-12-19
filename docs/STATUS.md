# Project status

Last updated: 2026-12-19, with the pull request "updates, backups and the getting-ready screen".

This is the hand-over note for the next piece of work. Keep it short and update
it in every pull request.

## Where things stand

- **Version**: 1.1.0, the first release with the Windows app (1.0.0 was the API
  alone). The number lives only in `pyproject.toml`; notes in `CHANGELOG.md`.
- **API**: complete and tested (650+ tests): chemicals, bottles, storage
  conflicts, expiry and low-stock alerts, GHS data from PubChem, users, roles and
  permissions. CORS allows the Windows app's window (`DESKTOP_ORIGINS` in
  `main.py`).
- **Old web pages** at `/ui` (login, dashboard): kept for now; the desktop app
  replaces them.
- **Desktop app** (`desktop/`, Svelte 5 + Vite): design tokens (flame-test
  palette), caesium logo, flask gauge, login screen, a placeholder workbench,
  the "getting ready" screen (`Splash.svelte`) and the update dialog
  (`UpdateDialog.svelte`), which share `StepList.svelte`. Browser preview: `docker compose up -d --build`, then
  http://localhost:8080 (the two Windows-only screens do not appear there).
- **Windows installer** (`desktop/src-tauri/`, `packaging/`,
  `src/chemstock/launcher.py`): Tauri 2 shell, API frozen with PyInstaller,
  EDB's portable PostgreSQL 17, NSIS installer for the current user, built and
  smoke-tested by `.github/workflows/windows-installer.yml`. The first start
  creates the owner `admin` and writes its password to
  `%LOCALAPPDATA%\ChemStockData\initial-password.txt`.
- **Updates**: online through GitHub Releases (`latest.json`, signed with the
  updater key), offline by running a newer installer. Before any database
  change the launcher saves a `pg_dump` backup in `ChemStockData\backups`
  (newest 10). Icons: raised caesium tile (app), 3D glass flask (installer).
- **Docker preview**: the API gets 60 seconds to start before failed health
  checks count, so `docker compose up` does not give up on a slow computer.

## Roadmap (one pull request each)

- [x] 1. Desktop foundation: rules, docs, design system, login screen, CI job,
  Docker preview
- [x] 2. Windows installer: the API frozen with PyInstaller, bundled PostgreSQL,
  Tauri shell, built by GitHub Actions
- [x] 3. Updates: online check of GitHub Releases, offline update with an
  installer, automatic database backup before updating
- [ ] 4. Dashboard and chemicals: element tiles, search, details with GHS data
- [ ] 5. Bottles: flask gauges, adding and editing
- [ ] 6. Alerts: expiry, low stock, storage conflicts ("broken bond")
- [ ] 7. Users, permissions and password change; several-computers mode
- [ ] 8. Polish: small screens, accessibility pass, screenshots in the README,
  Persian installation guide

## Known gaps

- Online updates can only be tried once two app releases are published:
  install 1.1.0, then publish a later version (1.1.1 or 1.2.0).
- Restoring a backup is manual for now (`pg_restore` from
  `resources\postgres\bin`); a restore button belongs with the settings screen.
- The first login comes from `initial-password.txt`; a first-run screen and
  password change in the app belong to step 7.
- Not tried yet: a Windows user folder with non-Latin letters (PostgreSQL has
  had trouble with such paths), and a computer without WebView2 and without
  internet.

## Facts for the next step

- Workflow: branch, pull request, green CI, squash merge (`CONTRIBUTING.md`).
  Design every new screen first and get it approved before writing code.
- API: FastAPI, interactive docs at `/docs`. Login is `POST /auth/login` with form
  fields `username` and `password`, answering a bearer token; `GET /auth/me`
  gives the current user.
- The desktop app reads the API address from `window.__CHEMSTOCK_API_BASE__`
  (set by the Windows shell), else `VITE_API_BASE` (default `/api`).
  `lib/desktop.js` holds the shell's commands; `isDesktop` is false in a browser.
- Settings come from environment variables (`src/chemstock/config.py`): the
  `POSTGRES_*` values and `SECRET_KEY` (at least 32 characters). PostgreSQL only;
  CI tests run against PostgreSQL 17. The launcher sets them from `server.json`.
- svelte-check runs with `--no-tsconfig` and TypeScript 5 pinned, because its
  TypeScript 7 backend cannot check plain-JavaScript Svelte files that way.
- Releases: raise `version` in `pyproject.toml`, add its section to
  `CHANGELOG.md`, merge, tag `vX.Y.Z`, publish the draft release.
  The updater's private key is a GitHub secret; its public key is in
  `tauri.conf.json` (`packaging/README.md`, "The updater key").
- Step 4 adds screens to the workbench (`Home.svelte`); its sheet number follows
  the notebook pattern (`برگه‌ی ۰۰۴ …`).
