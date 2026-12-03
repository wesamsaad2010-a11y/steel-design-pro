"""Pinned column base: axial force and shear, no moment.

Checked: concrete bearing (J8), anchor rod tension, shear and combined
tension and shear as threaded parts (J9 with Table J3.2 and J3.8).

Not checked yet (reported, the result is INCOMPLETE):
* base plate bending (AISC Design Guide 1);
* concrete anchorage of the rods (J9: ACI 318 Chapter 17 – breakout,
  pullout, side-face blowout, pryout).
"""

from __future__ import annotations

import math
from typing import Literal

from pydantic import Field

from steel_engine.connections import chapter_j as j
from steel_engine.connections.common import (
    ConnectionCheck,
    ConnectionError,
    ConnectionResult,
    StrictInput,
    check,
    result,
)
from steel_engine.core.units import MPA_PER_KSI

# ASTM F1554 specified minimum Fy, Fu (ksi); confirm the grade for the project
ANCHOR_RODS: dict[str, tuple[float, float]] = {
    "F1554-36": (36 * MPA_PER_KSI, 58 * MPA_PER_KSI),
    "F1554-55": (55 * MPA_PER_KSI, 75 * MPA_PER_KSI),
    "F1554-105": (105 * MPA_PER_KSI, 125 * MPA_PER_KSI),
}


class BasePlateInput(StrictInput):
    method: Literal["LRFD", "ASD"] = "LRFD"
    compression: float = Field(default=0.0, ge=0, description="N")
    tension: float = Field(default=0.0, ge=0, description="uplift, N")
    shear: float = Field(default=0.0, ge=0, description="N")
    plate_b: float = Field(gt=0, description="plate width B, mm")
    plate_n: float = Field(gt=0, description="plate length N, mm")
    plate_thickness: float = Field(gt=0)
    pedestal_b: float = Field(gt=0, description="concrete support width, mm (concentric)")
    pedestal_n: float = Field(gt=0, description="concrete support length, mm (concentric)")
    fc: float = Field(default=28.0, gt=0, description="concrete f'c, MPa")
    rods: int = Field(default=4, ge=2, le=16)
    rod_diameter: float = Field(default=24.0, gt=0, description="mm")
    rod_grade: Literal["F1554-36", "F1554-55", "F1554-105"] = "F1554-36"
    shear_by_rods: bool = True
    rods_in_shear: int | None = Field(default=None, ge=1, description="default: all rods")


def design_base_plate(inp: BasePlateInput) -> ConnectionResult:
    m = inp.method
    if inp.pedestal_b < inp.plate_b or inp.pedestal_n < inp.plate_n:
        raise ConnectionError("The concrete support must be at least as large as the plate")
    checks: list[ConnectionCheck] = []
    warnings: list[str] = []
    a1 = inp.plate_b * inp.plate_n
    # largest area geometrically similar to and concentric with A1
    k = min(inp.pedestal_b / inp.plate_b, inp.pedestal_n / inp.plate_n)
    a2 = k * k * a1
    if inp.compression > 0:
        checks.append(
            check("concrete_bearing", inp.compression, j.concrete_bearing(a1, a2, inp.fc), m)
        )

    _, fu = ANCHOR_RODS[inp.rod_grade]
    fnt, fnv = j.threaded_part_stresses(fu)
    d = inp.rod_diameter
    t_rod = inp.tension / inp.rods
    n_shear = inp.rods_in_shear or inp.rods
    v_rod = inp.shear / n_shear if inp.shear_by_rods else 0.0
    if inp.tension > 0:
        checks.append(check("rod_tension", t_rod, j.bolt_tension(d, fnt), m))
    if v_rod > 0:
        checks.append(check("rod_shear", v_rod, j.bolt_shear(d, fnv), m))
    if inp.tension > 0 and v_rod > 0:
        frv = v_rod / j.bolt_area(d)
        checks.append(
            check(
                "rod_tension_with_shear", t_rod, j.bolt_tension_with_shear(d, fnt, fnv, frv, m), m
            )
        )
    if inp.shear > 0 and not inp.shear_by_rods:
        warnings.append("Shear is taken by a shear lug or friction, which is not checked here")
    for c in checks:
        if c.name.startswith("rod"):
            c.clause = "J9, Table J3.2 threaded parts; " + c.clause

    not_checked = [
        "Base plate bending: needs AISC Design Guide 1",
        (
            "Anchorage of the rods in concrete (breakout, pullout, side-face blowout, pryout): "
            "needs ACI 318-19 Chapter 17 (J9)"
        ),
    ]
    notes = [
        f"A1 = {a1 / 1e6:.3f} m², A2 = {a2 / 1e6:.3f} m² (largest concentric similar area)",
        (
            f"Anchor rods {inp.rods} × Ø{d:g} mm {inp.rod_grade}: Fnt = 0.75Fu, Fnv = 0.450Fu "
            "(threads in the shear plane), nominal body area"
        ),
        "ASTM F1554 rods may have a body diameter below nominal; confirm the grade and diameter",
        (
            "J9: when rods resist horizontal force, the hole size, rod setting tolerance and "
            "horizontal movement of the column must be considered (shear assumed shared equally "
            "by the rods entered)"
        ),
    ]
    return result(
        "base_plate",
        m,
        checks,
        warnings,
        notes,
        not_checked,
        geometry={"A1": a1, "A2": a2, "rod_area": math.pi * d * d / 4},
    )
