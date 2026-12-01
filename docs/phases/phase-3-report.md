# Phase 3 report – Loads (ASCE 7-22)

Date: 2026-12-01 · Status: **complete, awaiting approval to start Phase 4**

Projects are expected in Saudi Arabia and the Gulf. Site values (basic wind
speed V, exposure, SDS, SD1, S1, TL) are always entered by the user, for
example from SBC 301 or the ASCE Hazard Tool. The engine never assumes them.
Rain and snow loads are deferred, as decided.

## Completed features

**Load model (project file schema 1.2.0)**

- Load cases of type D, L, Lr, S, R, W, E (ASCE 7-22 Section 2.2) with nodal
  loads and member loads. Member loads can be uniform or trapezoidal, or point
  loads, in global or local directions. A "projected" option gives loads per
  horizontal length.
- Each case records the generator, every input, the equations used and its
  status (VALIDATED / NOT VALIDATED).
- Files from schema 1.1.0 migrate automatically.

**Load generators (engine + API + app)**

| Generator | Code basis | Status |
| --- | --- | --- |
| Dead / live area load (kPa or psf) on rafters, roof beams or truss top-chord joints, by tributary width | statics | VALIDATED |
| Roof live load Lr = Lo R1 R2, Lo = 20 psf | 7-22 Section 4.8, Eq. 4.8-1, Table 4.3-1 | VALIDATED |
| Seismic equivalent lateral force | 7-22 Section 12.8: Ta (12.8-8), T = Ta, Cs (12.8-3 to 12.8-7), V = Cs W (12.8-1), vertical distribution (12.8-12, 12.8-13), Ie (Table 1.5-2) | VALIDATED |
| Wind velocity pressure qz | 7-22 Eq. 26.10-1, Kz (Table 26.10-1 with the Chapter 28 Exposure B footnote), Kd (Table 26.6-1), Ke (Table 26.9-1), GCpi (Table 26.13-1) | VALIDATED |
| Wind on frames, low-rise envelope procedure | 7-22 Chapter 28, Eq. 28.3-1, Figure 28.3-1 (load cases 1 and 2, every windward corner, +GCpi and −GCpi), Section 28.3.2.1 zone 2/3 rule, minimum load of Section 28.3.6 | **NOT VALIDATED** (see below) |

- Seismic weight comes from the selected dead load cases plus member
  self-weight, lumped at the nodes.
- Wind gives 16 cases from Figure 28.3-1 plus 2 minimum-load cases. A wall or
  roof strip that crosses a zone boundary (such as the 2a end zone) gets the
  sum of its parts. This makes the resultant on each frame exact for the
  tributary model.

**Load combinations**

- LRFD combinations 1a–5a (Section 2.3.1) and 6–7 (Section 2.3.6).
- ASD combinations 1a–7a (Section 2.4.1) and 8–10 (Section 2.4.5).
- Ev = 0.2 SDS D (Eq. 12.4-4a), Eh = ρ QE, both seismic signs.
- Optional 0.5L factor (Exception 1).
- Only the project's design method is generated. Duplicate combinations are
  removed. All factors are VALIDATED.

**App**

- Structural model → **Loads**:
  - generators with forms in m/kPa/m/s or ft/psf/mph;
  - a list of load cases showing their status and notes;
  - a load diagram drawn on the 3D/2D model;
  - delete and replace with confirmation;
  - combination generation.
- All new screens are in English and Arabic.

Screenshots: `wind-load-diagram.png`, `wind-form.png`, `load-cases.png`.

## Check against your copy of ASCE 7-22

Every factor was read from the PDF you uploaded. The check found these errors
in the first draft, which are now fixed:

- **Seismic period:** the draft used T = Cu·Ta. Section 12.8.2 allows Ta
  directly when there is no analysis; Cu·Ta is only the upper limit on an
  analysed period. T = Ta is now used, and Cu·Ta is shown for Phase 4.
- **Seismic equation numbers:** the draft used the ASCE 7-16 numbers. They
  are now the 7-22 numbers, 12.8-3 to 12.8-7 and 12.8-12/13.
- **Kz above the gradient height:** the draft refused heights above zg. Kz is
  now 2.41 up to 3,280 ft, per Table 26.10-1 note 1.
- **Kz in Exposure B:** for Chapter 28, Kz is now at least 0.70 below 30 ft,
  per the table footnote.
- **Combination labels:** they now use the standard's numbers (1a–7a, 6–10).

**Why Chapter 28 wind stays NOT VALIDATED:** the coefficients match Figure
28.3-1. But turning the figure's zones into frame loads involves choices that
should be checked against a published worked example before the status is
raised:
- the 2a end strip on each frame;
- which side wall is zone 1 in load case 2;
- the zone 2/3 distance measured along the ridge in load case 2.

The case notes state these choices.

## Test results (run 2026-12-01)

| Suite | Result |
| --- | --- |
| Engine unit tests (`engine/tests`) | 124 passed |
| Backend API tests (`backend/tests`) | 25 passed |
| Flutter unit + widget tests | 34 passed (5 skipped: contract tests without a server) |
| Flutter ↔ live server contract tests | 5 passed |
| ruff, mypy (strict), flutter analyze | no issues |
| `flutter build web --release` | builds |

Wind tests compare against hand calculations:
- qh;
- zone 1 / 1E strips;
- the 2.5 he split of the windward rafter;
- load case 2 side walls;
- the horizontal force balance of a frame;
- the minimum-load totals.

## Main files

- Engine: `engine/steel_engine/model/loads.py` and
  `engine/steel_engine/loads/{combinations,gravity,seismic,wind,wind_low_rise,service}.py`.
- Engine I/O: `engine/steel_engine/io/{schema,migrations}.py`.
- API: `backend/app/api/v1/loads.py`.
- App: `mobile/lib/features/loads/{loads_page,load_forms}.dart`,
  `mobile/lib/features/model/{model_view,model_edits}.dart`,
  `mobile/lib/data/structural.dart`, `mobile/lib/core/units.dart`.
- Tests: `engine/tests/unit/test_{combinations,gravity_loads,seismic,wind_velocity,wind_low_rise,load_service}.py`,
  `backend/tests/test_loads_api.py`, `mobile/test/widget/loads_test.dart`.

## Known limitations

- **Deferred:**
  - rain (Chapter 8) and snow (Chapter 7);
  - snow combinations are refused.
- **Wind, not covered yet:**
  - Chapter 27 directional procedure (buildings that are not low-rise, i.e.
    h > 60 ft or h > least dimension);
  - open buildings and canopies;
  - monoslope and multi-gable roofs;
  - truss roofs;
  - torsional load cases (Figure 28.3-2), required unless a Section 28.3.2
    exception applies;
  - parapets and overhangs;
  - end-wall zones 5/6, which load the longitudinal bracing.
  These cases are refused or noted, never approximated.
- **Components and cladding (Chapter 30):** pressures for purlins, girts and
  sheeting are not included. They will come with cold-formed purlin and girt
  design, where they are used.
- **Seismic:**
  - only Method 2 (Eq. 12.8-3);
  - no spectrum (Method 1);
  - no 12.8.1.3 SDS cap;
  - no Ω0 combinations;
  - no vertical-irregularity checks.
  R, SDS, SD1, S1 and TL are your inputs.
- Load cases from templates only cover rafters, beams, columns and truss top
  chords. You can't edit loads per member in the app yet.
- **Next phase:** analysis of the frames under these loads is Phase 4.

## Run commands (Windows, PowerShell)

```powershell
cd steel-design-pro
git pull
.\.venv\Scripts\Activate.ps1
pip install -e "engine[dev]" -e "backend[dev]"
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Second terminal:

```powershell
cd steel-design-pro\mobile
flutter pub get
flutter run -d chrome
```

Open a project → Structural model → Loads.

Tests:

```powershell
cd engine;  pytest -q;  cd ..
cd backend; pytest -q;  cd ..
cd mobile;  flutter test test/unit test/widget
$env:SDP_TEST_SERVER="http://127.0.0.1:8000"; flutter test test/contract
```
