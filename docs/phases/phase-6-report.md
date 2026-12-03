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

## Part B (2026-12-03): end plates, base plate bending, anchorage

Sources supplied by the person (used for checking only, not stored in the
repository): AISC Design Guide 4 2nd ed., AISC Design Guide 1 2nd ed.,
ACI 318-19 (SI) Chapter 17. Every equation was read from these texts; the
scanned ACI pages were read as images.

### Extended end plate (`engine/steel_engine/connections/end_plate.py`)

4E, 4ES and 8ES, rafter to column flange (knee) or rafter to rafter (splice),
DG4 thick-plate procedure:

| Check | Source |
| --- | --- |
| Bolt rupture, no prying: Mnp = 2Pt Σh, φ 0.75 | DG4 Eq. 3.7 – 3.9, Ft = Fnt (Table J3.2) |
| End plate yielding: φb Fyp tp² Yp ≥ 1.11 φMnp | DG4 Eq. 3.10, Tables 3.1 – 3.3 |
| Extended part shear yielding / rupture (4E) | DG4 Eq. 3.12, 3.13 |
| End plate stiffener thickness and local buckling (4ES, 8ES) | DG4 Eq. 3.15, 3.16 |
| Compression bolts: shear, bearing / tearout on plate and column flange | DG4 Eq. 3.17 – 3.19, J3-1, J3-6 |
| Flange weld (max(Ffu, 0.6FyAfb)), web weld develops 0.6Fy·tw, web weld in shear | DG4 Step 13, J2-4, J2-5 |
| Column flange yielding, unstiffened or stiffened | DG4 Eq. 3.20, Tables 3.4, 3.5 |
| Column web local yielding, buckling, crippling | DG4 Eq. 3.24, 3.26, 3.29 – 3.31 (J10-8, J10-4/5) |
| Panel-zone shear (demand Ffu) | J10.6 |

Also: effective plate width ≤ bf + 25.4 mm, gauge ≤ bf, pf minimum, Group
120/150 only, DG4 Table 3.7 tested ranges (warnings).

### Base plate (`base_plate.py`)

| Check | Source |
| --- | --- |
| Plate yielding on the bearing side (m, n, λn′) | DG1 3.1.2 |
| Plate bending from uplift, rods inside the flanges (45° spread about the web) | DG1 Example 4.5 |

### Anchorage in concrete (`anchors_aci.py`), LRFD only

| Check | ACI 318-19 |
| --- | --- |
| Steel in tension, Nsa = Ase futa (futa ≤ 1.9fya, 860 MPa) | 17.6.1.2 |
| Concrete breakout in tension, hef limit near 3+ edges, ψed, ψc | 17.6.2 |
| Pullout of headed rods, Np = 8 Abrg f′c, ψc,P | 17.6.3 |
| Side-face blowout (single or along an edge) | 17.6.4 |
| Steel in shear 0.6 Ase futa, × 0.8 on a grout pad | 17.7.1.2b, 17.7.1.2.1 |
| Concrete breakout in shear, narrow member limit, ψed, ψc, ψh | 17.7.2 |
| Pryout, kcp | 17.7.3 |
| Interaction ≤ 1.2 | 17.8 |
| φ factors (with or without supplementary reinforcement) | Table 17.5.3(a – c) |

### Validation

| Test | Reference | Agreement |
| --- | --- | --- |
| 4E Example A: Mnp 11,251 k-in, Yp 148.2, tp,req 1.19 in., Yc 170.1 / 309.1, web 309 / 330 / 268 kips | DG4 Chapter 4 | ≤ 0.1 % |
| 4E Example B: Mnp 5,735 k-in, φMnp 4,301, tp,req 0.85 in., Rn 213 kips | DG4 Chapter 4 | ≤ 0.1 % |
| 4ES: Yp 194.6, tp,req 1.03 in., hst/ts 9.67 | DG4 Chapter 4 | ≤ 0.1 % |
| 8ES: Mnp 11,470 k-in, Yp 277.6, Yc 224.6 / 377.7, tp,req 0.87 in. | DG4 Chapter 4 | ≤ 0.1 % |
| Base plate Example 4.2: φPp 716 kips, m 3.97, λn′ 3.11 in. | DG1 Chapter 4 | ≤ 0.1 % |
| Uplift Example 4.5: lever arm 1.825 in., beff 3.65 in., Mu = T·a | DG1 Chapter 4 | exact |
| ACI breakout, pullout, steel, shear breakout, pryout, interaction | hand calculation | 1e-9 |

Notes: DG4 bolt shear and net areas differ from the examples because
AISC 360-22 uses larger holes for 1 in. and above and Fnv = 54/68 ksi; DG1
Example 4.2 prints n with B = 18.5 in. while the plate is 18 in.; the
program uses 18 in.

### Test results (run 2026-12-03, part B)

| Suite | Result |
| --- | --- |
| Engine unit tests | 184 passed |
| Backend API tests | 34 passed |
| Flutter unit + widget tests | 48 passed (5 skipped without a server) |
| Flutter ↔ live server contract tests | 5 passed (all four connections, app defaults PASS) |
| ruff, mypy (strict), flutter analyze | no issues |

Screenshots: `end-plate.png`, `base-plate-6b.png`.

## Known limitations

- Forces are entered by the engineer; they are not yet taken from the
  analysis results automatically.
- Shear tab: elastic bolt-group method (conservative compared with the
  instantaneous centre method of the AISC Manual); coped beams not covered.
- Gusset: the weld takes the brace force only (no uniform force method).
- End plate: thick-plate behaviour only (thin plates with prying need DG16,
  not supplied); axial force in the rafter not included; column continuity
  plates (DG13) not designed, reported NOT IMPLEMENTED when used; ASD is a
  φ → Ω conversion of the LRFD guide (NOT VALIDATED).
- Base plate: pinned only (no moment, DG1 3.3 / 3.4); shear by friction or a
  shear lug and the column-to-plate weld for uplift are reported NOT
  IMPLEMENTED; rods outside the column flanges under uplift not covered.
- Anchorage: cast-in headed rods only, concentric load, cracked or uncracked
  normal-weight concrete; anchor reinforcement (17.5.2.1) and the seismic
  requirements of 17.10 (SDC C to F) are not included; LRFD only. A plain
  pedestal often fails in breakout: such designs need anchor reinforcement,
  which the program does not design.
