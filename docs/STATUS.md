# Project status

Last updated: 2026-12-19, with the pull request "Windows installer".

This is the hand-over note for the next piece of work. Keep it short and update
it in every pull request.

## Where things stand

- **API 1.0.0**: complete and tested (650+ tests): chemicals, bottles, storage
  conflicts, expiry and low-stock alerts, GHS data from PubChem, users, roles and
  permissions. CORS allows the Windows app's window (`DESKTOP_ORIGINS` in
  `main.py`).
- **Old web pages** at `/ui` (login, dashboard): kept for now; the desktop app
  replaces them.
- **Desktop app** (`desktop/`, Svelte 5 + Vite): design tokens (flame-test
  palette), caesium logo, flask gauge, login screen and a placeholder workbench.
  Browser preview: `docker compose up -d --build`, then http://localhost:8080.
- **Windows installer** (`desktop/src-tauri/`, `packaging/`,
  `src/chemstock/launcher.py`): Tauri 2 shell, API frozen with PyInstaller,
  EDB's portable PostgreSQL 17, NSIS installer for the current user, built and
  smoke-tested by `.github/workflows/windows-installer.yml`. The first start
  creates the owner `admin` and writes its password to
  `%LOCALAPPDATA%\ChemStockData\initial-password.txt`.
- **Docker preview**: the API gets 60 seconds to start before failed health
  checks count, so `docker compose up` does not give up on a slow computer.

## Roadmap (one pull request each)

- [x] 1. Desktop foundation: rules, docs, design system, login screen, CI job,
  Docker preview
- [x] 2. Windows installer: the API frozen with PyInstaller, bundled PostgreSQL,
  Tauri shell, built by GitHub Actions
- [ ] 3. Updates: online check of GitHub Releases, offline update with an
  installer, automatic database backup before updating
- [ ] 4. Dashboard and chemicals: element tiles, search, details with GHS data
- [ ] 5. Bottles: flask gauges, adding and editing
- [ ] 6. Alerts: expiry, low stock, storage conflicts ("broken bond")
- [ ] 7. Users, permissions and password change; several-computers mode
- [ ] 8. Polish: small screens, accessibility pass, screenshots in the README,
  Persian installation guide

## Known gaps

- No window during the first start (10-20 s while the database is created). A
  "getting ready" screen needs a design approved first.
- The first login comes from `initial-password.txt`; a first-run screen and
  password change in the app belong to step 7.
- Not tried yet: a Windows user folder with non-Latin letters (PostgreSQL has
  had trouble with such paths), and a computer without WebView2 and without
  internet.

## Facts for the next step

- Workflow: branch, pull request, green CI, squash merge (`CONTRIBUTING.md`).
- API: FastAPI, interactive docs at `/docs`. Login is `POST /auth/login` with form
  fields `username` and `password`, answering a bearer token; `GET /auth/me`
  gives the current user.
- The desktop app reads the API address from `window.__CHEMSTOCK_API_BASE__`
  (set by the Windows shell), else `VITE_API_BASE` (default `/api`).
- Settings come from environment variables (`src/chemstock/config.py`): the
  `POSTGRES_*` values and `SECRET_KEY` (at least 32 characters). PostgreSQL only;
  CI tests run against PostgreSQL 17. The launcher sets them from `server.json`.
- svelte-check runs with `--no-tsconfig` and TypeScript 5 pinned, because its
  TypeScript 7 backend cannot check plain-JavaScript Svelte files that way.
- For step 3:
  - The app version lives only in `desktop/package.json`; a `vX.Y.Z` tag that
    matches it makes a draft GitHub Release with the installer.
  - Add `tauri-plugin-updater`, generate the signing key pair
    (`npm run tauri signer generate`), keep the private key in a GitHub secret
    (`TAURI_SIGNING_PRIVATE_KEY`), set `bundle.createUpdaterArtifacts` and
    publish `latest.json` with the release.
  - Backup before migrating: call `pg_dump` (in `resources\postgres\bin`) in
    `run()` of `src/chemstock/launcher.py`, just before `run_migrations()`,
    into `ChemStockData\backups`.
