# Steel Design Pro

Structural steel design application for simple steel structures (PEMB, portal
frames, canopies, trusses) to **AISC 360-22** and **ASCE/SEI 7-22**.

> Engineering aid only. Results must be reviewed by a qualified engineer.
> Reports are not sealed or approved by a licensed engineer.

| Part | Folder | Technology |
| --- | --- | --- |
| Calculation engine | `engine/` | Python 3.11+, pure package `steel_engine` (no web/UI code) |
| API service | `backend/` | FastAPI, SQLAlchemy, SQLite (PostgreSQL later) |
| Mobile app | `mobile/` | Flutter 3.50 (Android, iOS; web and Windows for development) |
| Project file schema | `schema/project.schema.json` | JSON Schema of `.sdp.json` files |

Current status: **Phase 8 – PDF reports** (structural calculation report with
contents, numbered sections, tables and figures, every result traced to its
load case or combination, member and clause; drawings attached). See
[docs/phases/phase-8-report.md](docs/phases/phase-8-report.md) (earlier:
[Phase 7](docs/phases/phase-7-report.md), [Phase 6](docs/phases/phase-6-report.md), [Phase 5](docs/phases/phase-5-report.md),
[Phase 1](docs/phases/phase-1-report.md), [Phase 2](docs/phases/phase-2-report.md),
[Phase 3](docs/phases/phase-3-report.md), [Phase 4](docs/phases/phase-4-report.md)). Modules that are
not implemented are shown as such in the app and in `GET /api/v1/health`.

## Run on Windows

Prerequisites: [Python 3.12+](https://www.python.org/downloads/),
[Git](https://git-scm.com/download/win),
[Flutter SDK 3.50.1 stable](https://docs.flutter.dev/get-started/install/windows),
Google Chrome. For Android also install Android Studio and create an emulator.

**Terminal 1 – engine server (PowerShell):**

```powershell
git clone https://github.com/wesamsaad2010-a11y/steel-design-pro.git
cd steel-design-pro
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e "engine[dev]" -e "backend[dev]"
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API documentation is then at http://localhost:8000/docs.

**Section catalogues (one time, before starting the server).** The AISC and
ArcelorMittal tables are licensed data, so they are not stored on GitHub.
Import your own copies (same terminal, venv active, from the repository root):

```powershell
python tools\import_aisc_shapes.py "C:\path\to\SHAPE160.xlsx"
python tools\import_arcelormittal.py "C:\path\to\Sections and Merchant Bars-ArcelorMittal_V2026-2.xlsx"
```

Each import writes a CSV plus a manifest (source file name, SHA-256, date) to
`engine/steel_engine/data/sections/`. Without them the app still works with
built-up and cold-formed sections and marks the catalogues as "not imported".

**Terminal 2 – app:**

```powershell
cd steel-design-pro\mobile
flutter pub get
flutter run -d chrome          # quickest
flutter run -d emulator-5554   # Android emulator (see `flutter devices`)
```

On the Android emulator open **Settings** in the app and set the engine server
URL to `http://10.0.2.2:8000`. On a real phone use your PC's network address
(for example `http://192.168.1.20:8000`) and allow port 8000 in Windows Firewall.
iOS builds need a Mac with Xcode.

## Tests

```powershell
cd engine;  pytest -q;  cd ..
cd backend; pytest -q;  cd ..
cd mobile;  flutter test test/unit test/widget
# Contract tests: start the server first, then
$env:SDP_TEST_SERVER="http://127.0.0.1:8000"; flutter test test/contract
```

## Rules this codebase follows

- Engineering calculations live only in `engine/`, never in UI code.
- Every equation carries its code, edition, clause and equation number.
- Unverified calculations are flagged `NOT_VALIDATED`; unimplemented ones `NOT_IMPLEMENTED`.
- Code editions are never mixed within a project.
- Section properties are imported from the AISC Shapes Database, never typed by hand.
