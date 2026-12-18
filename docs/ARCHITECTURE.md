# Architecture

## Pieces

1. **API** (`src/chemstock/`): FastAPI, SQLAlchemy and PostgreSQL. All rules live
   here; the domain logic is pure Python.
2. **Desktop interface** (`desktop/`): Svelte 5, built by Vite into static files.
   It talks to the API over HTTP only, never to the database.
3. **Windows shell** (`desktop/src-tauri/`): Tauri 2 shows the interface in a
   native window (Windows' own WebView2) and starts the bundled server. Updates
   come in step 3 of the roadmap.
4. **Bundled server** (`src/chemstock/launcher.py`, built by `packaging/`): the
   API and its launcher frozen with PyInstaller, plus EDB's portable PostgreSQL
   binaries. On first start it creates the database in the user's app-data
   folder and runs the migrations.

```
┌──────────── ChemStock.exe ────────────┐
│  Tauri window ── Svelte interface     │
│        │ HTTP (127.0.0.1)             │
│  chemstock-server (API, PyInstaller)  │
│        │                              │
│  PostgreSQL (bundled)                 │
└───────────────────────────────────────┘
```

## Starting and stopping (Windows app)

1. `ChemStock.exe` (Tauri) picks a free port on `127.0.0.1` and starts
   `resources\server\chemstock-server.exe` with a hidden console, passing the data
   folder, PostgreSQL's `bin` folder and the port. A second start of the app only
   brings the open window forward (single-instance plugin).
2. The launcher takes a lock file, so only one server runs per data folder.
3. On the first start it writes `server.json` (random `SECRET_KEY` and database
   password) and runs `initdb` into a temporary folder that is renamed to
   `pgdata` only when complete.
4. It starts PostgreSQL with `pg_ctl` on another free port, reachable from this
   computer only (`listen_addresses = '127.0.0.1'`, password login).
5. It hands the settings to the API as environment variables, creates the
   database, runs `alembic upgrade head`, and on an empty database creates the
   owner `admin` with a random password in `initial-password.txt`.
6. It serves the API with uvicorn. The shell polls `GET /health`, then opens the
   window and gives the interface the address as
   `window.__CHEMSTOCK_API_BASE__`. The API allows the window's origin
   (`http://tauri.localhost`) through CORS.
7. Closing the app closes the server's standard input; the server then stops
   and runs `pg_ctl stop -m fast`. This also happens if the app crashes. A
   PostgreSQL left running anyway is stopped and restarted on the next start.

Data folder, `%LOCALAPPDATA%\ChemStockData`:

```
server.json             secrets made on the first start
initial-password.txt    first login of the owner (delete after changing it)
pgdata\                 the PostgreSQL cluster
logs\server.log         launcher and API (secrets never logged)
logs\postgresql.log     PostgreSQL
logs\desktop.log        the Tauri shell
```

The install folder holds only the program; the data folder is separate, so
reinstalling or uninstalling never touches the database.

## Modes

- **One computer** (default): the app starts its own server on `127.0.0.1` and
  works without internet access.
- **Several computers** (later): one computer shares its server on the local
  network; the others choose "connect to another computer" and enter its
  address. The same installer serves both cases.

## Updates (planned)

- **Online**: on start, the app reads `latest.json` from the newest GitHub
  Release. Updates are signed with the project's Tauri update key, so a modified
  file is refused. No paid Windows code-signing certificate is used, so Windows
  SmartScreen warns on the first install ("More info", then "Run anyway").
- **Offline**: run a newer installer, for example from a USB stick. Data stays in
  the app-data folder.
- Before the database is migrated after an update, the app writes a backup
  (`pg_dump`) to a backups folder.
- The installer comes from `.github/workflows/windows-installer.yml` on a
  Windows runner (free for public repositories): on a `vX.Y.Z` tag it is
  attached to a draft GitHub Release. See `packaging/README.md`.

## Browser preview

`docker compose up -d --build` runs PostgreSQL, the migrations, the API (port
8000) and the interface behind nginx (port 8080). nginx forwards `/api/` to the
API, so the interface uses the same address in the preview and in development
(`npm run dev` proxies `/api` to port 8000).

## Why these choices

- **Tauri rather than Electron**: a small installer, Windows' own web engine, and
  signed updates built in.
- **Svelte rather than React**: less code for the same screens and a small build
  without a runtime library.
- **PostgreSQL inside the bundle rather than SQLite**: the API and its tests
  target PostgreSQL; switching would change behaviour and double the testing. It
  also lets one computer serve others later.
