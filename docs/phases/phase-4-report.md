# Phase 4 report – Structural analysis

Date: 2026-12-01 · Status: **complete, awaiting approval to start Phase 5**

Phase 4 adds a 3D frame analysis engine. It solves every load case and
combination of the project model. The app shows the deformed shape,
internal-force diagrams, reactions and the equilibrium check. Results are
calculated on demand and are not saved in the project file.

## Completed features

**First-order linear elastic analysis (engine)**

- Direct stiffness method, 3D frame elements with 6 degrees of freedom per
  node (Euler-Bernoulli: shear deformation neglected).
- End releases by static condensation. Truss members carry axial force only.
- Loads:
  - nodal loads;
  - uniform, trapezoidal and partial member loads;
  - point loads;
  - global, local and projected directions;
  - member self-weight (A × density × g) on dead load cases with
    `self_weight`.
- Load cases are solved together (one factorisation); combinations by
  superposition.
- Results:
  - nodal displacements and reactions;
  - N, Vy, Vz, T, My, Mz at 11 stations per member, plus extra stations at
    load points (both sides of a point load);
  - member deflections from double integration of M/EI.
- Checks:
  - a global equilibrium check of forces and moments for every result set;
  - unstable structures (mechanisms) are reported with the free degrees of
    freedom;
  - missing sections or materials and models without supports are refused;
  - degrees of freedom without stiffness, such as rotations at truss-only
    joints, are restrained automatically and listed as a warning.
- Status: **VALIDATED** (benchmarks below).

**Second-order elastic analysis (engine)**

- Optional. P-Δ and P-δ by consistent geometric stiffness, iterated until the
  axial forces converge (tolerance 1e-6, at most 30 iterations).
- Frame members are subdivided into 4 elements for P-δ. Each combination is
  solved on its own, because superposition does not hold. Load cases stay
  first-order.
- Moments between subdivision points include the N × deflection lever.
- If the axial forces reach the elastic buckling load, the run stops with a
  clear "unstable" message.
- The result label says plainly: **the AISC Direct Analysis Method stiffness
  reductions (0.8 EI, τb) and notional loads are not applied**. Those belong
  to design in Phase 5. First-order results are never labelled second-order.

**API**

- `POST /api/v1/analysis/run` with `{model, second_order, segments}`.
  Responses are gzip-compressed. Errors return 422 with the reason.
- `POST /api/v1/loads/area` takes a new `self_weight` option (dead cases
  only).
- The health endpoint now lists the analysis module as AVAILABLE.

**App** (English and Arabic)

- Structural model → **Analysis**. The button is enabled once load cases
  exist.
- Run button with a second-order switch. The analysis label and any warnings
  are shown at the top of the results.
- Result-set selector: every combination and load case.
- Drawn on the 2D/3D model:
  - the deformed shape (exaggerated, maximum value labelled);
  - N, Vz, My diagrams (2D), plus Vy, T and Mz for 3D models;
  - moments on the tension side.
- Summary:
  - maximum displacement and its node;
  - the equilibrium check;
  - for second-order runs, the iterations and amplification.
- Reactions table and, for a tapped member, its forces at every station, in
  kN / kN·m or kip / kip·ft.
- A result set that uses a NOT VALIDATED load case (for example Chapter 28
  wind) is marked NOT VALIDATED.
- The dead area-load form has an "Include member self-weight" switch, on by
  default.

Screenshots (single portal frame, 24 m span, built-up I 600×200, combination
1.4D with self-weight; and a 6-bay braced building):
- `analysis-deformed.png`: second-order run, deformed shape, 26.06 mm
  maximum, amplification 1.003.
- `analysis-moment.png`: My diagram, 88.43 kN·m at the knees.
- `analysis-tables.png`: reactions and member 1 station values.
- `analysis-3d.png`: 3D building, deformed shape.

## Verification

| Benchmark | Reference | Agreement |
| --- | --- | --- |
| Cantilever: tip load, torque, minor-axis bending | PL³/3EI, TL/GJ, PL | 1e-5 (output rounding) |
| Simply supported UDL | 5wL⁴/384EI, wL²/8 | 1e-5 |
| Fixed-fixed beam, UDL and point load (moment jump at the load) | fixed-end formulas | 1e-5 |
| Trapezoidal partial load, projected load | statics, equilibrium | 1e-5 |
| Pinned-base portal, lateral load | H/2 base shear (exact for a rigid rafter) | 2e-3 |
| Truss, propped cantilever with release | statics, 3wL/8 | 1e-5 |
| Self-weight and combinations | A·ρ·g·L, superposition | 1e-5 |
| 3D braced building, dead and wind cases | PyNite 3.2.1 (independent open-source solver, test-only) | displacements and reactions match |
| Cantilever column with axial load (P-Δ) | exact solution H/P (tan kL / k − L) | 0.2 % |
| Pinned beam-column with UDL (P-δ) | exact w/k² (sec(kL/2) − 1) | 0.5 % |
| Tension member, buckling above Pcr, zero axial load | stiffening, "unstable" error, equals first-order | pass |

In the demo building, the roof braces were given a 200 mm built-up I so that
the model would run. They sag 24.9 mm under their own weight over 13.5 m,
which matches 5wL⁴/384EI exactly.

Performance (76 members, 20 load cases, 57 combinations):
- first-order: about 0.8 s;
- second-order: about 15 s (about 0.2 s per combination).

## Test results (run 2026-12-01)

| Suite | Result |
| --- | --- |
| Engine unit tests (`engine/tests`) | 139 passed |
| Backend API tests (`backend/tests`) | 27 passed |
| Flutter unit + widget tests | 37 passed (5 skipped: contract tests without a server) |
| Flutter ↔ live server contract tests | 5 passed (now include first- and second-order analysis) |
| ruff, mypy (strict), flutter analyze | no issues |
| `flutter build web --release` | builds |

## Main files

- Engine: `engine/steel_engine/analysis/{elements,linear,second_order,run}.py`.
- API: `backend/app/api/v1/analysis.py`, `backend/app/api/v1/loads.py`.
- App:
  - `mobile/lib/features/analysis/analysis_page.dart`;
  - `mobile/lib/data/analysis.dart`;
  - the results overlay in `mobile/lib/features/model/model_view.dart`.
- Tests:
  - `engine/tests/unit/test_analysis_{linear,second_order,crosscheck}.py`;
  - `backend/tests/test_analysis_api.py`;
  - `mobile/test/widget/analysis_test.dart`.
- Docs: local axes and result signs in `docs/sign-conventions.md`.

## Known limitations

- **No shear deformation** (Euler-Bernoulli). This is acceptable for
  slender frames, but less exact for deep, short members.
- **Z-section product of inertia (Ixy) is ignored.** The analysis warns when
  a section has one. Unsymmetric bending of Z purlins is handled in purlin
  design.
- **Braces act in tension and compression.** Tension-only rod bracing is not
  modelled yet, so give braces a section that matches the intended
  behaviour.
- **Second-order uses nominal stiffness.** The Direct Analysis Method
  reductions and notional loads come with design in Phase 5. Second-order
  results alone are not a complete AISC Chapter C stability analysis.
- Second-order runs take about 15 s for a typical building. The app shows a
  progress bar.
- Results are not saved in the project file. Run the analysis again after
  changing the model.
- Out of scope:
  - dynamic or response-spectrum analysis;
  - support springs and settlements;
  - temperature loads.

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

Open a project → Structural model → Sections & materials (assign sections) →
Loads (add cases and combinations) → Analysis → Run analysis.

Tests:

```powershell
cd engine;  pytest -q;  cd ..
cd backend; pytest -q;  cd ..
cd mobile;  flutter test test/unit test/widget
$env:SDP_TEST_SERVER="http://127.0.0.1:8000"; flutter test test/contract
```
