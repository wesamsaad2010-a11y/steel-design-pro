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
* `beta` is the roll angle (degrees) of the section about local x.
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
