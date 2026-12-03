# Phase 5 report – Member design

Date: 2026-12-02 · Status: **complete, waiting for approval**

Part A adds member design to AISC 360-22 by the Direct Analysis Method
(Chapter C), serviceability checks against project criteria, and a PASS /
FAIL screen in the app. Part B adds cold-formed purlin and girt design to
AISI S100-16 (2020) with ASCE 7-22 Chapter 30 components-and-cladding wind
pressures.

> **Verification against the code texts.** Every AISC equation used was read
> against the text of AISC 360-22 (Sections B4.1, C2, D2, E1, E3, E4, E7,
> F1 to F6, F13.2, G1, G2, G6 and H1), and every AISI equation against
> AISI S100-16 (2020) (B4.1, F2.1, F2.1.1, F2.1.3, F3.2.1, F4.1, G2.1, G2.3,
> H2, I6.2.1 and L2). The Chapter 30 (GCp) curves were read from the ASCE
> 7-22 figures. Design runs are now labelled VALIDATED. This means the
> equations match the code text and the tests below; it is not an engineer's
> approval, and results must be checked by the engineer of record.

### Corrections found while reading AISC 360-22

- Eq. F6-4 (minor-axis flange local buckling): 0.70 E (the 2016 value 0.69 E
  was used).
- G6 minor-axis shear: Cv2 from Eq. G2-9 to G2-11 (was Cv1).
- Cantilevers (free end with no support or connection): Cb = 1.0 (F1(c)).
- F13.2 proportioning notes reported (h/tw > 260, aw > 10).
- Compression results renamed Fn (2022 notation).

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
- Run: the method label and validation status, any warnings, a pass / fail summary, the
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

## Part B: purlins and girts (AISI S100-16)

- Simple-span C or Z purlin (roof) or girt (wall), uniform load normal to the
  cladding. Inputs: section D, B, lip, t, R; ASTM A653 SS50 Cl. 1 or A1011
  SS50; span, spacing, roof slope, bridging lines (0 to 4); unfactored dead,
  roof live and wind (toward and away from the cladding).
- Combinations from ASCE 7-22 Section 2.3 / 2.4 (same generator as frames).
- Elastic buckling by the finite strip method (Appendix 2.2): local and
  distortional minima of the signature curve; centreline geometry, sharp
  corners, sheathing rotational restraint not counted (conservative).
- Load toward the cladding: Mne = My, then F3.2.1 local and F4.1
  distortional.
- Load away from the cladding: the R method of I6.2.1 when the user confirms
  its panel and fastener conditions (Table I6.2.1-1, insulation factor);
  otherwise F2.1 lateral-torsional buckling per segment between bridging
  lines (Cb per segment, F2.1.1-1 for C, F2.1.3-2 for Z) with local and
  distortional buckling.
- Shear G2.1 with Vcr from G2.3 (kv = 5.34), bending and shear H2-1,
  deflection with Ieff from L2-1 under Lr (L/180) and W (L/150); the
  factor on W for deflection (default 1.0) is editable on the screen.
- Table B4.1-1 DSM limits are checked first; outside them the section is
  NOT APPLICABLE.
- ASCE 7-22 Chapter 30 Part 1 pressures: Figure 30.3-1 (walls, zones 4 and
  5) and Figures 30.3-2A to 2C (gable roofs up to 27°), log interpolation on
  the effective wind area (span × max(spacing, span/3)), 16 psf minimum.
- App: **Purlins and girts** from the project page. Inputs are saved in
  `settings.purlins` (schema 1.4.0). The wind helper computes the zone
  pressures and fills both wind fields from the zone you pick.

Not covered (shown on the screen): continuous or lapped spans, web crippling
at the supports (G5), wind on roofs steeper than 27°, the rotational
restraint of the sheeting. Example (Z200×70×20×2, span 6 m, spacing 1.5 m,
V = 45 m/s, Exposure C, zone 2, two bridging lines): bending 0.87 inward,
0.97 uplift, but wind deflection L/150 fails at 1.44 – the deflection limit
and the wind factor are project choices.

Screenshots: `purlin-inputs.png`, `purlin-wind-cc.png`, `purlin-results.png`.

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
| Finite strip: plate in compression, pure bending | k = 4.0 and 23.9 | 1e-4, 5e-3 |
| Finite strip: long I column | Euler load | 1 % |
| AISI F2.1, F3.2.1, F4.1, G2.1 regime limits | continuity, hand calculation | 1e-3 |
| Purlin gravity demand and capacity | wL²/8, φ·min(Mnl, Mnd) | 1e-3 |
| Chapter 30 pressures | figure end points and qh·Kd·(GCp − GCpi) | 1e-9 |

The Manual checks need the licensed AISC database and are skipped in CI.

## Test results (run 2026-12-02)

| Suite | Result |
| --- | --- |
| Engine unit tests | 166 passed |
| Backend API tests | 31 passed |
| Flutter unit + widget tests | 44 passed (5 skipped: contract tests without a server) |
| Flutter ↔ live server contract tests | 5 passed (include a design run and a purlin run) |
| ruff, mypy (strict), flutter analyze | no issues |

## Next

Phase 6 (connections), after approval. Continuous and lapped purlins and
web crippling can be added to part B on request.

## Main files

- Engine: `engine/steel_engine/design/{aisc360,members,serviceability}.py`,
  `engine/steel_engine/model/design.py`,
  `engine/steel_engine/analysis/second_order.py`.
- API: `backend/app/api/v1/design.py`.
- App: `mobile/lib/features/design/design_page.dart`,
  `mobile/lib/data/design.dart`.
- Purlins: `engine/steel_engine/coldformed/{fsm,aisi,purlin}.py`,
  `engine/steel_engine/loads/wind_cc.py`, `backend/app/api/v1/coldformed.py`,
  `mobile/lib/features/coldformed/purlin_page.dart`.
- Tests: `engine/tests/unit/test_{aisc360,design_members,coldformed}.py`,
  `mobile/test/widget/purlin_test.dart`,
  `backend/tests/test_design_api.py`, `mobile/test/widget/design_test.dart`.
