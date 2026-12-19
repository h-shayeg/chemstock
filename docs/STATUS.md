# Project status

Last updated: 2026-12-19, with the pull request "workbench and chemicals" (step 4).

This is the hand-over note for the next piece of work, and the starting point of
a new chat with the assistant. Keep it short and update it in every pull request.

## Where things stand

- **Version**: 1.2.0 (the number lives only in `pyproject.toml`; notes in
  `CHANGELOG.md`). 1.0.0 was the API alone, 1.1.0 the first Windows app.
- **API**: complete and tested: chemicals, bottles (inventory items), storage
  conflicts, expiry and low-stock alerts, GHS data from PubChem, users, roles
  and permissions. A bottle's location is still free text.
- **Desktop app** (`desktop/`, Svelte 5): login; workbench (`Workbench`);
  chemicals as element tiles with search and order (`Chemicals`); a chemical's
  page with GHS diamonds and its bottles (`ChemicalDetail`); add, edit and
  delete (`ChemicalForm`); getting-ready screen and update dialog. Screens have
  hash addresses (`lib/routes.js`). Browser preview: `docker compose up -d
  --build`, then http://localhost:8080.
- **Windows installer and updates**: Tauri 2 shell, API frozen with
  PyInstaller, portable PostgreSQL 17, NSIS installer built and smoke-tested by
  `.github/workflows/windows-installer.yml`; signed online updates through
  GitHub Releases, offline updates by running a newer installer, a `pg_dump`
  backup before every database change.

## Roadmap (one pull request each)

- [x] 1. Desktop foundation: rules, docs, design system, login screen, CI, Docker preview
- [x] 2. Windows installer: frozen API, bundled PostgreSQL, Tauri shell, GitHub Actions
- [x] 3. Updates: GitHub Releases, offline installer, backup before updating
- [x] 4. Workbench and chemicals: element tiles, search, GHS details, add/edit/delete
- [ ] 5. Warehouses: halls, shelf rows, bays and levels; open halls; tags and roles; 3D map
- [ ] 6. Bottles and containers: add and edit with the address picker; safety on placing
- [ ] 7. Alerts: expiry, low stock, storage conflicts across the store
- [ ] 8. Users, permissions and password change; several-computers mode
- [ ] 9. Polish: small screens, accessibility pass, screenshots, Persian install guide

## What the warehouse needs (agreed for steps 5 and 6)

The department's store has no cabinets. It has halls; a hall has rows of
shelving; a row has bays ("خانه"); a bay has levels ("طبقه"). An address reads
"سالن ۲ › ردیف ۳ › خانه ۲ › طبقه ۵".

- **Building it in the app (step 5)**: create a hall and its rows in one go
  ("4 rows, 5 bays each, 6 levels each"); all bays of a row have the same number
  of levels by default, exceptions are edited one by one. Each level has a
  height, for the safety rules.
- **Open halls**: a hall can be "without shelves" (drums, barrels, sacks). The
  operator still organises it: defines rows or areas inside it, each with a
  name, a role and tags, and places containers in them.
- **Tags and roles**: halls and shelves take optional free-text tags. Every
  shelf (row, bay or level) or open-hall area has a role: one of the standard
  storage groups (default; flammable, oxidizing/reactive, corrosive, health,
  general) or a custom role written by hand.
- **3D map (step 5)**: a real 3D view that turns and zooms, built from the
  structure; shelves coloured by role; clicking a bay lists its chemicals;
  searching a chemical lights up where it is.
- **Safety on placing a container (step 6)**: a warning when it goes next to an
  incompatible chemical or on a shelf whose role does not fit; an error that
  blocks the placing when the risk is too high (for example, an acid in glass on
  a high level). Containers get a type (bottle, drum, barrel, sack) and a
  material (glass, plastic, metal). The exact rule table is designed and
  approved first, in step 5's design.
- The API changes in steps 5 and 6 (new tables and a migration); the existing
  free-text locations stay readable.

## Known gaps

- Restoring a backup is manual for now (`pg_restore` from `resources\postgres\bin`).
- The first login comes from `initial-password.txt`; password change in the app
  is step 8.
- Not tried yet: a Windows user folder with non-Latin letters, and a computer
  without WebView2 and without internet.

## How the work is done (read this first in a new chat)

- The owner writes in Persian and wants answers in Persian; instructions are
  written out in full in every message, never "as before".
- The assistant writes the code and sends it as a patch file; the owner saves
  it to the Windows Downloads folder and pastes the bash commands the assistant
  gives into WSL (`~/projects/chemstock`). Files the owner sends back are saved
  to Downloads by those commands too.
- Every change: branch, pull request, green CI (and the Windows build when it
  runs), squash merge. Releases as in `packaging/README.md`.
- **Design first**: every new screen is drawn in a Claude design canvas and
  approved before any code. The approved canvases so far: "ChemStock step 3
  screens" and "ChemStock step 4 screens".
- No duplicated or dirty code: shared components and helpers (see
  `CONTRIBUTING.md`); docs and this note updated in every pull request.
- Tokens are scarce: no re-reading of whole files, no repeated work, short
  answers.
- The GitHub repository is public (`h-shayeg/chemstock`), so a new chat can read
  it directly instead of asking for a zip.

## Facts for the next step (step 5)

- Design first: the hall/row builder, the open-hall organiser, tags and roles,
  the 3D map, and the safety rule table.
- API: FastAPI, docs at `/docs`; locations today are `InventoryItem.location`
  (text); storage conflicts are computed per location string
  (`src/chemstock/compatibility.py`, `routers/storage_conflicts.py`).
- Permissions: "viewer" reads; "member" and above change data (`canChange()`
  in `lib/format.js` mirrors this).
- For the 3D map, WebView2 supports WebGL; a library such as three.js is the
  likely choice (decide in the design).
