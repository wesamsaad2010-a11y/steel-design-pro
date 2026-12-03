# Phase 6 report – Connection design (part A)

Date: 2026-12-03 · Status: **part A complete; part B waits for the
documents listed under "Next"**

Part A adds connection design to AISC 360-22 Chapter J: a library of the
Chapter J limit states, three connections, the API and a Connections screen.
Every equation was read against the AISC 360-22 text.

## Completed features

**Chapter J limit-state library** (`engine/steel_engine/connections/chapter_j.py`)

- Bolts: Table J3.2 stresses (Groups 120, 144, 150, 200, A307; threads
  included or excluded); shear and tension (J3-1), long-joint reduction
  (Table J3.2 note c), combined tension and shear (J3-2, J3-3a/b), slip
  resistance (J3-4) with ksc for tension (J3-5a/b), bearing and tearout
  (J3-6a to J3-6f).
- Metric and inch bolts with standard holes (Table J3.3M / J3.3), minimum
  edge distances (Table J3.4M / J3.4) and pretensions (Table J3.1M / J3.1);
  detailing checks J3.4, J3.5, J3.6; net hole width (B4.3b).
- Fillet welds: J2-4 with Table J2.5, directional factor J2-5, effective
  length of long end-loaded welds (J2-1, J2.2b(d)), minimum size (Table
  J2.4), maximum size (J2.2b(b)).
- Connecting elements: tension yielding and rupture (J4-1, J4-2), shear
  yielding and rupture (J4-3, J4-4), block shear (J4-5), compression (J4.4
  with Chapter E above Lc/r = 25), rectangular plate flexure (F11-1, F11-3
  to F11-5).
- Concrete bearing (J8-1, J8-2), anchor rods as threaded parts (J9, Table
  J3.2).
- Flanges and webs with concentrated forces (J10-1 to J10-10), ready for the
  moment connections of part B.

**Connections**

| Connection | Checks |
| --- | --- |
| Shear tab (single plate, bolted to the beam web, welded to the support) | bolts (elastic method with e = a, lesser of shear and bearing/tearout on plate and beam web), plate shear yielding and rupture, block shear, plate flexure (yielding or lateral-torsional buckling), flexural rupture, weld for V and V·a, detailing |
| Brace gusset (bolted brace, gusset welded to the support) | bolt group, slip (optional), Whitmore tension yielding and rupture, block shear of gusset and brace, gusset compression (J4.4), weld with kds, detailing |
| Pinned base plate | concrete bearing, anchor rod tension, shear and combined; **INCOMPLETE**: plate bending and concrete anchorage not checked |

A connection with a limit state that is not implemented is marked
**INCOMPLETE** and lists what is missing; it is never shown as PASS.

**App:** Connections from the project page; inputs saved in
`settings.connections` (schema 1.5.0), forces in kN or kip, dimensions in mm
or in. Screenshots: `shear-tab.png`, `base-plate.png`.

## Verification

| Test | Reference | Agreement |
| --- | --- | --- |
| Table J3.1M, J3.2, J3.3M, J3.4M, J2.4 values | AISC 360-22 text | exact |
| Bolt shear, J3-3a/b limits (0.3Fnt at full shear) | hand calculation | 1e-9 |
| Slip J3-4, ksc J3-5a | hand calculation | 1e-9 |
| Bearing / tearout, J2-4, J2-1, J2-5 (kds = 1.5 at 90°) | hand calculation | 1e-9 |
| Block shear, J4.4, J8 cap 1.7f'c | hand calculation | 1e-9 |
| J10-5a = J10-5b at lb/d = 0.2; J10-4 = 2 × J10-5a | continuity | 1e-9 |
| F11-3 / F11-4 at 1.9E/Fy | continuity | 2e-3 |
| Shear tab bolt forces, plate shear and flexure | hand calculation | 1e-9 |
| Gusset Whitmore width and block shear areas | hand calculation | 1e-9 |

## Test results (run 2026-12-03)

| Suite | Result |
| --- | --- |
| Engine unit tests | 176 passed |
| Backend API tests | 33 passed |
| Flutter unit + widget tests | 47 passed (5 skipped: contract tests without a server) |
| Flutter ↔ live server contract tests | 5 passed (include all three connections) |
| ruff, mypy (strict), flutter analyze | no issues |

## Known limitations

- Forces are entered by the engineer; they are not yet taken from the
  analysis results automatically.
- Shear tab: elastic bolt-group method (conservative compared with the
  instantaneous centre method of the AISC Manual); coped beams not covered.
- Gusset: the weld takes the brace force only (no uniform force method).
- Base plate: plate bending and concrete anchorage not checked (INCOMPLETE).

## Next (part B)

Needs these texts from the person:

1. AISC Design Guide 1 – base plate bending, fixed bases.
2. AISC Design Guide 16 (or 4) – end-plate moment connections (rafter to
   column, ridge splice).
3. ACI 318-19 Chapter 17 – anchorage in concrete.
