# Phase 5 report – Member design (part A)

Date: 2026-12-01 · Status: **part A complete (hot-rolled and built-up
I-members); part B (cold-formed purlins and girts, Chapter 30 C&C wind) not
started**

Part A adds member design to AISC 360-22 by the Direct Analysis Method
(Chapter C), serviceability checks against project criteria, and a PASS /
FAIL screen in the app.

> **All design results are NOT VALIDATED.** The AISC 360-22 equations were
> written from the published specification structure and checked against
> hand calculations and the AISC Manual design tables (below), but not yet
> against the text of the specification itself, which has not been available
> in this environment (`AISC360_VERIFIED = False`). Every design run says so
> in its label and warnings. The flag is set only after every equation has
> been read against the PDF.

## Completed features

**Direct Analysis Method (engine)**

- Second-order elastic analysis (P-Δ and P-δ) of every combination with:
  - 0.8 E and 0.8 G for all members (C2.3(a));
  - τb = 1.0 with the additional notional load 0.001 αYi (C2.3(c));
  - notional loads 0.002 αYi (Eq. C2-1) in every combination, so 0.003 αYi
    in total, at every node in proportion to its gravity load;
  - gravity-only combinations are run with notional loads in +X and −X
    (and ±Y in 3D); combinations with lateral load take the direction of the
    lateral resultant.
- ASD: the analysis runs at 1.6 × the ASD combination and results are
  divided by 1.6 (C2.1(d)).
- K = 1 for all members (C3).
- If a combination reaches elastic buckling, the run stops and names the
  members above 80 % of their weak-axis Euler load.
- Truss members use the axial ("string") geometric stiffness.

**Member strength (engine, `steel_engine/design/aisc360.py`)**

Doubly symmetric I-shapes: AISC W, M, S, HP; European IPE, HE, HD, HL, HP,
UB, UC; built-up I with equal flanges.

| Check | Clauses |
| --- | --- |
| Width-to-thickness classification | Table B4.1a (compression), B4.1b (flexure) |
| Tension yielding | D2(a), Eq. D2-1 |
| Compression | E3 (flexural), E4 (torsional), E7 (slender elements, effective width) |
| Flexure x-x | F2, F3, F4, F5; Cb from Eq. F1-1 per unbraced segment |
| Flexure y-y | F6 |
| Shear | G2.1 (web), G6 (flanges) |
| Combined | H1.1 (H1-1a/b); H1.2 for axial tension |

Not yet covered (members report NOT IMPLEMENTED or tension yielding only):
channels, angles, tubes, pipes, tees, singly symmetric built-up I, tension
rupture (needs connection details, Phase 6), web local effects, torsion.

**Serviceability (project criteria)**

- Vertical deflection of beams, rafters and truss chords under each L, Lr and
  S case: against member length / `vertical_ratio` (default 180).
- Column drift under each W case × `wind_factor`: against height /
  `drift_ratio` (default 100).
- The defaults are starting values only and are labelled so; the user sets
  the project criteria.

**Project file (schema 1.3.0)**

- `model.member_design`: buckling lengths (x-x, y-y, torsion) and unbraced
  lengths of the +z and −z flanges, per member. Migration 1.2.0 → 1.3.0.
- `settings.serviceability`: the limits above.

**API**

- `POST /api/v1/design/run` with `{model, method, limits}`. Errors return 422
  with the reason. The health endpoint lists design as AVAILABLE.

**App** (English and Arabic)

- Structural model → **Design**. Enabled once combinations exist.
- Design lengths per member role (columns, rafters, ...), and serviceability
  limits.
- Run: the method label, NOT VALIDATED warnings, a pass / fail summary, the
  model coloured by ratio (green ≤ 0.9, orange 0.9–1.0, red > 1.0, grey not
  checked), and members sorted by ratio.
- Tap a member: every check with clause, limit state, governing combination,
  position, demand / capacity and intermediate values (Lp, Lr, Cb, Fcr, ...).
- Serviceability table.

Screenshots (single portal frame, 24 m span, built-up I 600×200 columns and
rafters, A572-50, rafter purlin bracing 1.5 m and fly braces 3 m, wind 45 m/s
Exposure C, 60 second-order analyses in 0.9 s):
- `design-inputs.png`: design lengths and limits.
- `design-results.png`: columns fail at 1.053 (H1-1b, L21), rafters pass at
  0.522; serviceability table.
- `design-member-checks.png`: member 1 checks.

## Verification

| Test | Reference | Agreement |
| --- | --- | --- |
| W18X50, Fy 50 ksi: φMp, φVn | AISC Manual Table 3-2: 379 kip·ft, 192 kip | ±0.6 |
| W14X90 (noncompact flange): φMn | Manual Table 3-2: 574 kip·ft | ±0.6 |
| W14X132, Lc = 30 ft: φPn | Manual Table 4-1a: 892 kip | ±1.5 |
| F2 LTB at Lp and Lr, F3 at λr, F5 at Lr | continuity of the regimes | 3e-3 (rounded constants of F2-6) |
| E3-2 / E3-3 at Fy/Fe = 2.25; E7 effective widths | hand calculation | 1e-6 |
| Simple beam, Lb = L/2: Mu, Cb, φMn, Vu | hand calculation | 1e-4 |
| Cantilever column, DAM | exact H tan(kL)/k with 0.8 EI and 0.003 P | 0.5 % |
| ASD | Ω and 1.6 load level | 1e-6 |
| Deflection 5wL⁴/384EI, drift PH³/3EI | hand calculation | 1e-3 |

The Manual checks need the licensed AISC database and are skipped in CI.

## Test results (run 2026-12-01)

| Suite | Result |
| --- | --- |
| Engine unit tests | 153 passed |
| Backend API tests | 29 passed |
| Flutter unit + widget tests | 42 passed (5 skipped: contract tests without a server) |
| Flutter ↔ live server contract tests | 5 passed (now include a design run) |
| ruff, mypy (strict), flutter analyze | no issues |

## Still to do in Phase 5

1. Read every equation against the AISC 360-22 text, then mark design
   VALIDATED. Needs the PDF.
2. Part B: cold-formed purlins and girts (AISI S100) with Chapter 30
   components and cladding wind. Needs the AISI S100 text.

## Main files

- Engine: `engine/steel_engine/design/{aisc360,members,serviceability}.py`,
  `engine/steel_engine/model/design.py`,
  `engine/steel_engine/analysis/second_order.py`.
- API: `backend/app/api/v1/design.py`.
- App: `mobile/lib/features/design/design_page.dart`,
  `mobile/lib/data/design.dart`.
- Tests: `engine/tests/unit/test_{aisc360,design_members}.py`,
  `backend/tests/test_design_api.py`, `mobile/test/widget/design_test.dart`.
