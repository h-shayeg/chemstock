# Contributing to ChemStock

These rules keep the project consistent. They apply to every change.

## Workflow

1. Start from an up-to-date `main` and create a branch named after its type:
   `feat/…`, `fix/…`, `docs/…`, `test/…`, `ci/…` or `chore/…`.
2. One topic per branch and per pull request.
3. Commit messages and pull-request titles follow
   [Conventional Commits](https://www.conventionalcommits.org/), in plain English:
   `feat: add low-stock alerts for chemicals`.
4. Open a pull request. CI must pass: Python lint and tests, and the desktop
   check, tests and build.
5. Squash-merge, then delete the branch. Nobody pushes directly to `main`.

## Every pull request

- Updates `docs/STATUS.md`: what changed and what comes next.
- Updates `README.md` when users see a difference.
- Updates `docs/ARCHITECTURE.md` or `docs/DESIGN.md` when it changes the
  structure or the visuals.
- Adds or updates tests for the behaviour it changes.
- Puts files where they belong (table below). A new top-level folder needs a
  line in this table first.

## Where files go

| Path | Contents |
|---|---|
| `src/chemstock/` | API: domain logic (pure Python), routers, models, schemas |
| `migrations/` | Alembic migrations, one per database change |
| `tests/` | Python tests (pytest) |
| `desktop/src/lib/` | Desktop logic without UI (API client, formatting), tests beside it as `*.test.js` |
| `desktop/src/components/` | Svelte components |
| `desktop/src/styles/` | Design tokens and shared styles |
| `desktop/src-tauri/` | Windows shell (from step 2 of the roadmap) |
| `packaging/` | Building the bundled server (from step 2) |
| `docs/` | Architecture, design language, project status |

## API rules

- Domain logic stays free of HTTP and database code.
- Safe by default: unknown hazard data is never treated as safe.
- Passwords and secrets never appear in errors, logs or the repository; secrets
  come from environment variables.
- Every database change gets an Alembic migration.
- `ruff check .` and `pytest` must pass.

## Desktop rules

- Persian, right-to-left text; Jalali dates; Persian digits for quantities.
  Formulas and CAS numbers stay Latin and left-to-right.
- Works offline: no CDNs and no fonts from the internet; everything ships in the
  build.
- Colours, fonts and radii come from the tokens in `desktop/src/styles/base.css`;
  no raw colour values in components.
- Follow `docs/DESIGN.md`, including its list of things to avoid.
- Accessibility: a visible label for every input, a visible focus ring, full
  keyboard access, WCAG AA contrast, reduced motion respected.
- `npm run check` (svelte-check, zero warnings), `npm test` (Vitest) and
  `npm run build` must pass.
- The access token is kept in `sessionStorage` only, so closing the app logs the
  user out.

## Interface code style

- Prettier formats `desktop/` (`.prettierrc.json`: single quotes, 100
  characters, the Svelte plugin). Run `npm run format` before a commit; CI runs
  `npm run format:check`.
- One component per idea, shared rather than copied: `ElementTile`, `Formula`,
  `Panel`, `SheetHead`, `StepList`. Rules about chemicals live in
  `lib/chemicals.js`, formatting in `lib/format.js`, addresses in
  `lib/routes.js`, API calls in `lib/api.js`.
- Screens have addresses (`#/chemicals/12`), so the back button works.

## Windows app rules

- The Tauri shell (`desktop/src-tauri/`) stays small: it starts the server and
  shows the window. Behaviour belongs in the API or the interface.
- `cargo fmt` and `cargo clippy` without warnings for Rust changes.
- The bundled server gets its settings as environment variables, like every
  other setup; secrets stay in the data folder and never reach a log.
- ChemStock has one version number, in `pyproject.toml`, for the whole
  product: the API reports it (`/health`, `/docs`), the interface shows it from
  `/health`, and the Windows build passes it to Tauri. No other file sets a
  version (`tests/test_version.py` checks this).
- A release: raise the version, add its section to `CHANGELOG.md` (Persian, one
  "- " line per change; the app shows it when it offers the update), merge, and
  push a `vX.Y.Z` tag that matches. See `packaging/README.md`.
- A change to the database schema ships as an Alembic migration only: the app
  backs up and migrates by itself on the next start.
