# Units, axes and sign conventions

These conventions apply to the engine, the API and the project file. The app
converts only for display.

## Units (engine internal)

| Quantity | Unit |
|---|---|
| Length, coordinates, section dimensions | mm |
| Force | N |
| Stress, E, G | MPa (N/mm²) |
| Density | kg/m³ |
| Linear weight of sections | kg/m |
| Angles | degrees |

US values are converted with exact factors (1 in = 25.4 mm,
1 lbf = 0.45359237 × 9.80665 N, 1 ft = 304.8 mm).

## Global axes

* **X**: across the building width (frame span direction).
* **Y**: along the building length; frame lines are at constant Y.
* **Z**: vertical, positive up.
* A single 2D frame lies in the **XZ** plane (`model.plane = "XZ"`).

## Member local axes

* Local x runs from `node_i` to `node_j`.
* For a member that is not vertical, local z is the component of global Z
  normal to x (pointing up), and y = z × x.
* For a vertical member, y = global Y and z = x × y (a column from bottom to
  top has z = −X).
* `beta` is the roll angle (degrees) of the section about local x (right-hand
  rule); it rotates y and z.
* The section's major axis x-x bends about local y (web along local z):
  section Ix is used as the local Iy and section Iy as the local Iz.
* End releases (`release_i`, `release_j`): `true` means the moment or torque
  is **not** transferred at that end. Truss elements carry axial force only.

## Section axes

* **x-x** is the major (strong) axis, **y-y** the minor axis.
* European catalogues use y-y (major) and z-z (minor): EN `Iy, Wel.y, Wpl.y,
  iy` map to engine `Ix, Sx, Zx, rx`; EN `Iz, ...` map to `Iy, ...`; EN `It`
  and `Iw` map to `J` and `Cw`.
* `x0`, `y0`: shear-centre position relative to the centroid (mm). For
  channels x is measured toward the flange tips, so the shear centre behind
  the web has a negative `x0`.

## Supports

`ux, uy, uz, rx, ry, rz` = `true` means that global displacement or rotation
is restrained. "Pinned" restrains the three translations; "fixed" restrains
all six.

## Analysis results (Phase 4)

Internal forces are given per member at stations measured from end i, in
member local axes:

| Component | Meaning |
|---|---|
| N | Axial force, positive in **tension** |
| Vy, Vz | Shear on the +x cut face, positive along +y / +z |
| T | Torque on the +x cut face, right-hand rule about +x |
| My | Bending about local y; positive puts the **−z fibre in tension** (sagging for a horizontal beam) |
| Mz | Bending about local z; positive puts the **−y fibre in tension** |

With these signs w'' = My / EIy and v'' = Mz / EIz. The app draws moment
diagrams on the tension side (positive My toward −z, positive Mz toward −y)
and shear and axial diagrams along +z (+y for Vy).

Displacements are global (ux, uy, uz in mm; rx, ry, rz in rad). Reactions are
the global forces and moments that the supports apply to the structure.
Member deflections (u, v, w) are total local displacements at the stations.

Results units: N and N·mm in the engine; the app shows kN and kN·m (SI) or
kip and kip·ft (US).

## Member design (Phase 5)

* Design forces are taken at every analysis station, in the member local
  axes above. Section x-x bending (strong axis) is local My.
* Positive My compresses the flange on local **+z**: the top flange of a
  beam or rafter. Its unbraced length is `lb_pos`. Negative My compresses the
  −z flange (the inside flange of a portal knee), with unbraced length
  `lb_neg`.
* For a vertical column local z = −X, so the "+z" flange is the flange
  facing −X.
* Demands and capacities are in N and N·mm in the engine; the app shows kN
  and kN·m (SI) or kip and kip·ft (US). Ratios are demand / available
  strength (φRn for LRFD, Rn/Ω for ASD).
* Serviceability displacements are in mm: vertical deflection is the largest
  global Z displacement along the member; drift is the horizontal movement of
  the column top relative to its bottom.
