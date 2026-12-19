# Architecture

## Pieces

1. **API** (`src/chemstock/`): FastAPI, SQLAlchemy and PostgreSQL. All rules live
   here; the domain logic is pure Python.
2. **Desktop interface** (`desktop/`): Svelte 5, built by Vite into static files.
   It talks to the API over HTTP only, never to the database.
3. **Windows shell** (`desktop/src-tauri/`): Tauri 2 shows the interface in a
   native window (Windows' own WebView2), starts the bundled server and installs
   signed updates (`tauri-plugin-updater`).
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
5. It hands the settings to the API as environment variables and creates the
   database. If this version needs database changes and the database already
   holds data, it first saves a full backup (`pg_dump`, custom format) to
   `backups\chemstock_<date>_<old revision>.dump`, keeping the newest 10; if the
   backup fails, it stops without touching the database. Then it runs
   `alembic upgrade head`, and on an empty database creates the owner `admin`
   with a random password in `initial-password.txt`.
6. It serves the API with uvicorn. The window opens at once with the "getting
   ready" screen: the launcher prints its steps on standard output
   (`STAGE init|start|backup|migrate|open`, `DETAIL <backup file>`), the shell
   passes them on as `startup` events, and the screen gives way when
   `GET /health` answers. The interface finds the server at
   `window.__CHEMSTOCK_API_BASE__`; the API allows the window's origin
   (`http://tauri.localhost`) through CORS.
7. Closing the app closes the server's standard input; the server then stops
   and runs `pg_ctl stop -m fast`. This also happens if the app crashes. A
   PostgreSQL left running anyway is stopped and restarted on the next start.

Data folder, `%LOCALAPPDATA%\ChemStockData`:

```
server.json             secrets made on the first start
initial-password.txt    first login of the owner (delete after changing it)
pgdata\                 the PostgreSQL cluster
backups\                pg_dump copies made before database changes (newest 10)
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

## Updates

- **Online**: after login, the shell reads `latest.json` from the newest
  published GitHub Release (`plugins.updater.endpoints` in `tauri.conf.json`).
  Offline or on any error nothing is shown. If a newer version exists, the
  interface offers it; on "update", the shell downloads the installer, checks
  its signature against the public key in `tauri.conf.json` (a modified file is
  refused), stops the server cleanly and runs the installer in passive mode,
  which replaces the program and opens it again. The next start makes the
  backup and runs the migrations (above).
- **Offline**: run a newer installer, for example from a USB stick. Data stays in
  the data folder, and the backup happens the same way.
- No paid Windows code-signing certificate is used, so Windows SmartScreen warns
  on the first install ("More info", then "Run anyway"). The updater's own
  signature is separate and free.
- The installer and `latest.json` come from
  `.github/workflows/windows-installer.yml` on a Windows runner (free for
  public repositories): on a `vX.Y.Z` tag they go into a draft GitHub Release.
  See `packaging/README.md`.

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
