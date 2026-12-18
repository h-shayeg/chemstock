# Project status

Last updated: 2026-12-19, with the pull request "desktop app foundation".

This is the hand-over note for the next piece of work. Keep it short and update
it in every pull request.

## Where things stand

- **API 1.0.0**: complete and tested (650+ tests): chemicals, bottles, storage
  conflicts, expiry and low-stock alerts, GHS data from PubChem, users, roles and
  permissions.
- **Old web pages** at `/ui` (login, dashboard): kept for now; the desktop app
  replaces them.
- **Desktop app** (`desktop/`, Svelte 5 + Vite): design tokens (flame-test
  palette), caesium logo, flask gauge, login screen and a placeholder workbench.
  Browser preview: `docker compose up -d --build`, then http://localhost:8080.
- **Docker preview**: the API gets 60 seconds to start before failed health
  checks count, so `docker compose up` does not give up on a slow computer.
- **Login screen**: the red notebook margin line was removed; it looked like
  a rendering fault.

## Roadmap (one pull request each)

- [x] 1. Desktop foundation: rules, docs, design system, login screen, CI job,
  Docker preview
- [ ] 2. Windows installer: the API frozen with PyInstaller, bundled PostgreSQL,
  Tauri shell, built by GitHub Actions
- [ ] 3. Updates: online check of GitHub Releases, offline update with an
  installer, automatic database backup before updating
- [ ] 4. Dashboard and chemicals: element tiles, search, details with GHS data
- [ ] 5. Bottles: flask gauges, adding and editing
- [ ] 6. Alerts: expiry, low stock, storage conflicts ("broken bond")
- [ ] 7. Users, permissions and password change; several-computers mode
- [ ] 8. Polish: small screens, accessibility pass, screenshots in the README,
  Persian installation guide

## Facts for the next step

- Workflow: branch, pull request, green CI, squash merge (`CONTRIBUTING.md`).
- API: FastAPI, interactive docs at `/docs`. Login is `POST /auth/login` with form
  fields `username` and `password`, answering a bearer token; `GET /auth/me`
  gives the current user.
- The desktop app reads the API address from `VITE_API_BASE` (default `/api`).
- Settings come from environment variables (`src/chemstock/config.py`): the
  `POSTGRES_*` values and `SECRET_KEY` (at least 32 characters). PostgreSQL only;
  CI tests run against PostgreSQL 17.
- For step 2: the Tauri window's origin must be allowed by CORS in `main.py`, and
  the bundled server must create `SECRET_KEY` on first start.
- svelte-check runs with `--no-tsconfig` and TypeScript 5 pinned, because its
  TypeScript 7 backend cannot check plain-JavaScript Svelte files that way.
