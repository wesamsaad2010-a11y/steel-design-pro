# Phase 2 report – Structural modelling

Date: 2026-12-01 · Status: **complete, awaiting approval to start Phase 3**

## Completed features

**Section database (engine + API + app)**

- **AISC Shapes Database v16.0**, imported from the official AISC Excel file:
  1,329 shapes (W, S, M, HP, C, MC, L, HSS rectangular/square, HSS round,
  Pipe), converted exactly from US units. W18X35 and W14X90 match the AISC
  Manual tables.
- **European sections**, imported from the ArcelorMittal "Sections and Merchant
  Bars" catalogue V2026-2 (EN 10365 dimensions): 695 sections (IPE 68, HE
  A/B/M/AA 124, HL 42, HD 43, HP 85, UB 211, UC 74, UPE 14, UPN 18, PFC 16).
  IPE 300 and HE 300 B match published EN tables; IPE 300 and the UPE 200
  shear centre match an independent finite-element model.
- **Built-up welded I-sections** (different top and bottom flanges): exact
  A, I, S, Z (plastic neutral axis); J and Cw by thin-plate formulas. Checked
  against finite elements: exact properties to 1e-6, Cw within 0.1 %, J within
  −1.3 to −2.7 % (conservative).
- **Cold-formed lipped C and Z** (purlins and girts) with rounded corners:
  properties calculated with the sectionproperties library (MIT) and checked
  against thin-walled theory (torsion constant, square-corner centreline
  model) and, for the warping method, AISC Design Guide 9 channel formulas.
- Both catalogues are licensed data: they are imported locally with
  `tools/import_aisc_shapes.py` and `tools/import_arcelormittal.py`, recorded
  with the source file's SHA-256, and are **not** stored on GitHub.
- Every property sheet shows its source; anything not validated is labelled
  NOT VALIDATED.

**Materials**

- ASTM A992, A36, A572 Gr 50, A500 Gr C (rectangular and round), A1085, A53 B
  (AISC Manual Table 2-4); cold-formed sheet A1011 SS50 and A653 SS50 Cl 1;
  EN 10025-2 S235, S275, S355. E = 29,000 ksi and G = 11,200 ksi per AISC 360-22.

**Structural model**

- Project file schema **1.1.0** (automatic migration from 1.0.0): materials,
  sections, nodes, members (role, section, material, frame/truss element,
  roll angle, end releases), supports, and the template used.
- **Geometry templates**: frame buildings (gable, mono-slope, flat; one or more
  spans; any number of bays; pinned or fixed bases; roof and wall X-bracing in
  chosen bays; eave and ridge struts; single 2D frame option), canopies
  (single column, two cantilevers, slope) and parallel-chord trusses (Pratt,
  Howe, Warren).
- **Model check**: duplicate ids, coincident nodes, missing nodes, sections or
  materials, zero-length members, unassigned sections or materials, unconnected
  nodes, no supports, disconnected parts.

**App**

- Project page → **Structural model**: interactive 3D view (rotate, zoom, pan,
  preset 3D/front/side/plan views) or 2D view for single frames; tap a member
  to see its role, nodes, length, section and material; colour key by member
  type; members without a section are drawn dashed; engine model check grouped
  by issue type, errors first.
- **Geometry wizard**: choose a template, enter dimensions in the project's
  units (m or ft), preview the model and its check, then save. Replacing
  existing geometry asks for confirmation first.
- **Sections and materials**: assign a section and a material to all members of
  each type (columns, rafters, bracing, struts, truss chords, webs ...).
- **Section database** (dashboard tile, also used as the section picker):
  search AISC and EN catalogues, view full properties in SI or US units, and
  calculate built-up and cold-formed sections from their dimensions.
- All new screens in English and Arabic.

## Test results (run 2026-12-01)

| Suite | Result |
| --- | --- |
| Engine unit tests (`engine/tests`) | 80 passed (67 passed + 13 skipped without the licensed catalogues, as in CI) |
| Backend API tests (`backend/tests`) | 20 passed |
| Flutter unit + widget tests | 29 passed |
| Flutter ↔ live server contract tests | 5 passed (with both catalogues imported) |
| ruff, mypy (strict), flutter analyze | no issues |
| `flutter build web --release` | builds |

Bugs found and fixed during the phase: the Warren truss had unstable top
joints (rebuilt with mid-panel joints); the EN importer missed the weight
column (it sits on a different header row); the EN shear-centre offset was
read with the wrong reference point. EN radii of gyration are now computed as
√(I/A) from the published I and A, because the catalogue rounds them to 0.1 cm
(up to 1.5 % error).

## Main files

- Engine: `engine/steel_engine/model/{elements,templates,checks}.py`,
  `engine/steel_engine/sections/{aisc,european,built_up,cold_formed,properties,resolve}.py`,
  `engine/steel_engine/materials/__init__.py`, `engine/steel_engine/io/{schema,migrations}.py`
- API: `backend/app/api/v1/modelling.py`
- Tools: `tools/import_aisc_shapes.py`, `tools/import_arcelormittal.py`
- App: `mobile/lib/features/model/*`, `mobile/lib/features/sections/section_browser_page.dart`,
  `mobile/lib/data/structural.dart`, `mobile/lib/core/units.dart`
- Docs: `docs/sign-conventions.md`, `docs/project-file-schema.md`, `README.md`
- Tests: `engine/tests/unit/test_{aisc_database,european_sections,built_up,cold_formed,materials,templates}.py`,
  `backend/tests/test_modelling_api.py`, `mobile/test/unit/structural_test.dart`,
  `mobile/test/widget/model_test.dart`, `mobile/test/contract/api_contract_test.dart`

## Known limitations

- Geometry comes from templates only. Editing single nodes, members or
  supports, and assigning sections per member (rather than per member type),
  are not in the app yet.
- Templates do not generate purlins, girts, crane beams, mezzanines, jack
  beams or multi-gable roofs. Canopies have one column line; trusses are
  parallel-chord only.
- Cold-formed properties are for the gross section. Effective widths
  (AISI S100) belong to member design (Phase 5). Supplier purlin catalogues are
  not included.
- EN angles and hollow sections are not imported (the catalogue sheet used has
  no torsion and warping constants for angles).
- S235/S275/S355 use the yield strength for thickness ≤ 16 mm. The reduction
  for thicker plates in EN 10025-2 is **not** applied automatically.
- AISC 360 design of European shapes (Phase 5) will use their geometry with
  AISC equations; tapered-flange UPN channels will need a warning there.
- Projects that use catalogue sections need the same catalogue imported on the
  server that opens them; otherwise the model check reports the section as
  unknown.
- The 3D view is an orthographic wireframe (no rendered member shapes).
- No loads, analysis or design yet (Phases 3–5).

## Run commands (Windows, PowerShell)

```powershell
cd steel-design-pro
git pull
.\.venv\Scripts\Activate.ps1
pip install -e "engine[dev]" -e "backend[dev]"
# one time: import the licensed section tables you own
python tools\import_aisc_shapes.py "C:\path\to\SHAPE160.xlsx"
python tools\import_arcelormittal.py "C:\path\to\Sections and Merchant Bars-ArcelorMittal_V2026-2.xlsx"
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Second terminal:

```powershell
cd steel-design-pro\mobile
flutter pub get
flutter run -d chrome
```

Tests:

```powershell
cd engine;  pytest -q;  cd ..
cd backend; pytest -q;  cd ..
cd mobile;  flutter test test/unit test/widget
$env:SDP_TEST_SERVER="http://127.0.0.1:8000"; flutter test test/contract
```
