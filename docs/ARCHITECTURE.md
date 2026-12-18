# Architecture

## Pieces

1. **API** (`src/chemstock/`): FastAPI, SQLAlchemy and PostgreSQL. All rules live
   here; the domain logic is pure Python.
2. **Desktop interface** (`desktop/`): Svelte 5, built by Vite into static files.
   It talks to the API over HTTP only, never to the database.
3. **Windows shell** (planned, `desktop/src-tauri/`): Tauri 2 shows the interface
   in a native window (Windows' own WebView2), starts the bundled server and
   installs updates.
4. **Bundled server** (planned, `packaging/`): the API frozen into one program
   with PyInstaller, plus portable PostgreSQL binaries. On first start it creates
   the database in the computer's app-data folder and runs the migrations.

```
┌──────────── ChemStock.exe ────────────┐
│  Tauri window ── Svelte interface     │
│        │ HTTP (127.0.0.1)             │
│  chemstock-server (API, PyInstaller)  │
│        │                              │
│  PostgreSQL (bundled)                 │
└───────────────────────────────────────┘
```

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
- A GitHub Actions workflow on a Windows runner builds the installer when a
  `vX.Y.Z` tag is pushed (free for public repositories).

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
