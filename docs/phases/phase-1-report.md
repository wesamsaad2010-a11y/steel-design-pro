# Phase 1 report – Project foundation

Date: 2026-12-01 · Status: **complete, awaiting approval to start Phase 2**

## Completed features

- Monorepo with `engine/` (Python calculation package), `backend/` (FastAPI),
  `mobile/` (Flutter), `schema/`, `docs/`, `tools/` and GitHub Actions CI.
- **Engine:** status flags (PASS/FAIL/WARNING/NOT_IMPLEMENTED/NOT_VALIDATED),
  code-edition registry (AISC 360-22 + ASCE 7-22 only, mixing refused),
  LRFD/ASD selection, SI/US unit system with exact conversion factors,
  project file schema v1.0.0 with validation, deterministic save/load,
  schema migration framework (with a tested example step), duplicate, content hash,
  module registry showing which phases are not implemented.
- **API (`/api/v1`):** health (engine version, codes, module status), list,
  create, get, save with version check (409 on conflicting edits), duplicate,
  archive/restore, export `.sdp.json` (Arabic file names supported), import
  with migration (never overwrites an existing project). OpenAPI docs at `/docs`.
- **App:** dashboard with all 12 entries from the brief, engine status card,
  recent projects; new project form with validation (name, location, client,
  engineer, building type, risk category, LRFD/ASD, SI/US, codes shown);
  project list (archived filter, duplicate, export, archive); project detail
  with editing, save and the 13-step workflow showing which phase delivers each
  step; import from file; settings (light/dark/system theme, English/Arabic
  with right-to-left layout, default units, engine server URL); offline cache
  of loaded projects (read-only when the engine is unreachable).
- Unimplemented modules open a page that says "Not implemented yet / Planned
  for Phase N". No mock results anywhere.

## Test results (run 2026-12-01)

| Suite | Result |
| --- | --- |
| Engine unit tests (`engine/tests`) | 23 passed |
| Backend API tests (`backend/tests`) | 11 passed |
| Flutter unit + widget tests | 11 passed |
| Flutter ↔ live server contract tests | 3 passed |
| ruff, mypy (strict), flutter analyze | no issues |
| `flutter build web --release` | builds |

The contract tests found one real bug during the phase: exporting a project
with an Arabic name crashed the server (HTTP headers cannot carry Arabic). Fixed
with an RFC 6266 UTF-8 file name and covered by a new test.

## Files

See the commit history on `main`. Main files:

- `engine/steel_engine/core/{status,codes,units}.py`, `engine/steel_engine/io/{schema,migrations,project_file}.py`, `engine/steel_engine/modules.py`
- `backend/app/main.py`, `backend/app/api/v1/{routes,schemas}.py`, `backend/app/db/{models,session,repository}.py`
- `mobile/lib/` (`app/`, `core/`, `data/`, `features/`, `l10n/app_en.arb`, `l10n/app_ar.arb`)
- `schema/project.schema.json`, `tools/export_schema.py`, `.github/workflows/ci.yml`, `docs/`

## Known limitations

- No engineering calculations exist yet; this phase is infrastructure only.
- The app needs the engine server to create or edit projects. Without it,
  previously loaded projects are viewable but read-only.
- The structural model sections of the project file (nodes, members, loads)
  are reserved and must be empty until Phase 2-3 defines them.
- Database tables are created directly; Alembic migrations start when the
  table layout first changes.
- Local cache uses shared_preferences (small JSON documents). The SQLite/drift
  cache in the architecture is introduced in Phase 2 when models get large.
- No user accounts or authentication: run the server only on a trusted network.
- Not yet run on a physical Android or iOS device (no device in the cloud
  workspace). Verified in tests, and visually in Chrome against a live server.
- Building-type names are translated in-app; engine error messages are English only.

## Run commands (Windows)

See [README](../../README.md#run-on-windows).
