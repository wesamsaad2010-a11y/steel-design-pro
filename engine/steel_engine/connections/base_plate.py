"""Pinned column base (I-section column): axial force and shear, no moment.

* Concrete bearing, AISC 360-22 J8.
* Base plate yielding under compression, AISC Design Guide 1 (2nd ed.)
  3.1.2 (cantilevers m, n and λn′), and under uplift with the rods inside the
  column flanges, one-way bending about the web with a 45° spread
  (DG1 Example 4.5).
* Anchor rods as threaded parts, J9 with Table J3.2 (tension, shear,
  combined).
* Anchorage of the rods in concrete, ACI 318-19 Chapter 17 (J9): see
  anchors_aci. Strength design only, so it is reported NOT CHECKED for ASD.

Rods: two lines, one on each side of the column web (``rod_gauge`` apart,
across the web), ``rods / 2`` rods in each line at ``rod_pitch``.
"""

from __future__ import annotations

import math
from typing import Literal

from pydantic import Field

from steel_engine.connections import anchors_aci as aci
from steel_engine.connections import chapter_j as j
from steel_engine.connections.common import (
    ConnectionCheck,
    ConnectionError,
    ConnectionResult,
    StrictInput,
    check,
    material,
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
    plate_material: str = "A36"
    column_depth: float = Field(default=300.0, gt=0, description="d, mm")
    column_flange_width: float = Field(default=200.0, gt=0, description="bf, mm")
    column_web: float = Field(default=8.0, gt=0, description="tw, mm")
    pedestal_b: float = Field(gt=0, description="concrete support width, mm (concentric)")
    pedestal_n: float = Field(gt=0, description="concrete support length, mm (concentric)")
    fc: float = Field(default=28.0, gt=0, description="concrete f'c, MPa")
    rods: int = Field(default=4, ge=2, le=16, description="even: two lines")
    rod_diameter: float = Field(default=24.0, gt=0, description="mm")
    rod_grade: Literal["F1554-36", "F1554-55", "F1554-105"] = "F1554-36"
    shear_by_rods: bool = True
    rods_in_shear: int | None = Field(default=None, ge=1, description="default: all rods")
    rod_gauge: float = Field(default=120.0, gt=0, description="between the two lines, mm")
    rod_pitch: float = Field(default=100.0, gt=0, description="along a line, mm")
    embedment: float = Field(default=300.0, gt=0, description="hef, mm")
    bearing_area: float = Field(
        default=670.0, gt=0, description="Abrg, net bearing area of head or nut, mm²"
    )
    cracked: bool = True
    supplementary_reinforcement: bool = False
    grout_pad: bool = True
    concrete_depth: float = Field(default=900.0, gt=0, description="ha, mm")
    shear_along_n: bool = True


def _validate(inp: BasePlateInput) -> None:
    if inp.pedestal_b < inp.plate_b or inp.pedestal_n < inp.plate_n:
        raise ConnectionError("The concrete support must be at least as large as the plate")
    if inp.rods % 2:
        raise ConnectionError("Enter an even number of rods (two lines, one each side of the web)")
    if inp.column_depth > inp.plate_n or inp.column_flange_width > inp.plate_b:
        raise ConnectionError("The column must fit on the plate (d ≤ N, bf ≤ B)")
    if inp.rod_gauge >= inp.plate_b or (inp.rods // 2 - 1) * inp.rod_pitch >= inp.plate_n:
        raise ConnectionError("The rods must lie within the plate")
    if inp.rod_gauge <= inp.column_web:
        raise ConnectionError("The rod gauge must be larger than the column web thickness")
    if inp.embedment >= inp.concrete_depth:
        raise ConnectionError("The embedment must be less than the concrete depth ha")
    try:
        aci.effective_area(inp.rod_diameter)
    except ValueError as exc:
        raise ConnectionError(str(exc)) from exc


def _plate_compression(inp: BasePlateInput, bearing: j.Strength) -> tuple[ConnectionCheck, float]:
    """DG1 3.1.2: tmin = l·sqrt(2Pu/(0.9FyBN)) written as a moment per unit
    width, fp·l²/2 ≤ φ·Fy·t²/4."""
    m = inp.method
    d, bf = inp.column_depth, inp.column_flange_width
    big_b, big_n = inp.plate_b, inp.plate_n
    mm_ = (big_n - 0.95 * d) / 2
    nn = (big_b - 0.8 * bf) / 2
    x = 4 * d * bf / (d + bf) ** 2 * inp.compression / bearing.available(m)
    lam = 1.0 if x >= 1 else min(1.0, 2 * math.sqrt(x) / (1 + math.sqrt(1 - x)))
    ln = lam * math.sqrt(d * bf) / 4
    ell = max(mm_, nn, ln)
    fp = inp.compression / (big_b * big_n)
    fy = material(inp.plate_material).Fy
    t = inp.plate_thickness
    s = j.Strength(
        fy * t**2 / 4,
        0.90,
        1.67,
        "DG1 3.1.2 (tmin = l·√(2Pu/(φFyBN)))",
        "base plate yielding (bearing side)",
    )
    c = check("plate_bending_compression", fp * ell**2 / 2, s, m, {"m": mm_, "n": nn, "λn'": ln})
    return c, ell * math.sqrt(2 * inp.compression / (s.available(m) * 4 / t**2 * big_b * big_n))


def design_base_plate(inp: BasePlateInput) -> ConnectionResult:
    m = inp.method
    _validate(inp)
    checks: list[ConnectionCheck] = []
    warnings: list[str] = []
    not_checked: list[str] = []
    notes: list[str] = []
    a1 = inp.plate_b * inp.plate_n
    # largest area geometrically similar to and concentric with A1
    k = min(inp.pedestal_b / inp.plate_b, inp.pedestal_n / inp.plate_n)
    a2 = k * k * a1
    bearing = j.concrete_bearing(a1, a2, inp.fc)
    geometry: dict[str, float] = {"A1": a1, "A2": a2}
    if inp.compression > 0:
        checks.append(check("concrete_bearing", inp.compression, bearing, m))
        c, tmin = _plate_compression(inp, bearing)
        checks.append(c)
        geometry["t_min_compression"] = tmin

    rod_fy, fu = ANCHOR_RODS[inp.rod_grade]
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
    for c in checks:
        if c.name.startswith("rod"):
            c.clause = "J9, Table J3.2 threaded parts; " + c.clause

    # plate bending from uplift (DG1 Example 4.5): rods inside the flanges
    n_line = inp.rods // 2
    if inp.tension > 0:
        inside = (
            inp.rod_gauge < inp.column_flange_width
            and (n_line - 1) * inp.rod_pitch < inp.column_depth
        )
        if inside:
            arm = (inp.rod_gauge - inp.column_web) / 2
            beff = 2 * arm if n_line == 1 else min(2 * arm, inp.rod_pitch)
            fy = material(inp.plate_material).Fy
            t = inp.plate_thickness
            s = j.Strength(
                fy * t**2 / 4,
                0.90,
                1.67,
                "DG1 Example 4.5 (45° spread, bending about the web)",
                "base plate yielding (uplift)",
            )
            checks.append(
                check(
                    "plate_bending_uplift",
                    t_rod * arm / beff,
                    s,
                    m,
                    {"arm": arm, "b_eff": beff},
                )
            )
            not_checked.append(
                "Column-to-base-plate weld for uplift (DG1 Example 4.5): not implemented"
            )
        else:
            not_checked.append(
                "Base plate bending from uplift with rods outside the column flanges: "
                "not implemented"
            )

    # anchorage in concrete (ACI 318-19 Chapter 17)
    if m == "LRFD":
        _aci_checks(inp, checks, warnings, notes, rod_fy, fu, t_rod)
    else:
        not_checked.append(
            "Anchorage in concrete (ACI 318-19 Chapter 17) uses factored loads: "
            "run with LRFD to check it"
        )

    if inp.shear > 0 and not inp.shear_by_rods:
        not_checked.append(
            "Shear transfer by friction or a shear lug (DG1 3.5.1, 3.5.2): not implemented"
        )
    notes += [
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
        "Pinned base: column moment is not considered (DG1 3.3, 3.4 not implemented)",
    ]
    geometry["rod_area"] = math.pi * d * d / 4
    return result(
        "base_plate",
        m,
        checks,
        warnings,
        notes,
        not_checked,
        geometry=geometry,
        label=f"AISC 360-22 J8, J9; AISC DG1 (2nd ed.); ACI 318-19 Ch. 17; {m}",
    )


def _aci_checks(
    inp: BasePlateInput,
    checks: list[ConnectionCheck],
    warnings: list[str],
    notes: list[str],
    fya: float,
    futa: float,
    t_rod: float,
) -> None:
    m = inp.method
    if inp.tension <= 0 and (inp.shear <= 0 or not inp.shear_by_rods):
        return  # no force on the rods
    da = inp.rod_diameter
    g = aci.Group(
        n_x=2,
        n_y=inp.rods // 2,
        sx=inp.rod_gauge,
        sy=inp.rod_pitch,
        bx=inp.pedestal_b,
        by=inp.pedestal_n,
        hef=inp.embedment,
        ha=inp.concrete_depth,
    )
    sup = inp.supplementary_reinforcement
    tension: list[ConnectionCheck] = []
    shear: list[ConnectionCheck] = []
    breakout = aci.breakout_tension(g, inp.fc, inp.cracked, sup)
    if inp.tension > 0:
        tension.append(check("anchor_steel_tension", t_rod, aci.steel_tension(da, fya, futa), m))
        tension.append(check("anchor_breakout_tension", inp.tension, breakout, m))
        tension.append(
            check("anchor_pullout", t_rod, aci.pullout(inp.bearing_area, inp.fc, inp.cracked), m)
        )
        sfb = aci.side_face_blowout(g, inp.bearing_area, inp.fc, sup)
        if sfb is not None:
            strength, n_edge = sfb
            tension.append(check("anchor_side_blowout", t_rod * n_edge, strength, m))
    if inp.shear > 0 and inp.shear_by_rods:
        n_shear = inp.rods_in_shear or inp.rods
        v_rod = inp.shear / n_shear
        shear.append(
            check(
                "anchor_steel_shear",
                v_rod,
                aci.steel_shear(da, fya, futa, inp.grout_pad),
                m,
            )
        )
        shear.append(
            check(
                "anchor_breakout_shear",
                inp.shear,
                aci.breakout_shear(g, inp.fc, da, inp.shear_along_n, inp.cracked, sup),
                m,
            )
        )
        shear.append(check("anchor_pryout", inp.shear, aci.pryout(g, breakout), m))
        notes.append(
            "Shear breakout: all shear on the rod row nearest the edge (oversized holes, "
            "ACI R17.7.2.1); concentric loading, ψec = 1"
        )
    checks += tension + shear
    if tension and shear:
        total = aci.interaction(max(c.ratio for c in tension), max(c.ratio for c in shear))
        if total is not None:
            checks.append(
                ConnectionCheck(
                    name="anchor_interaction",
                    clause="ACI 318-19 17.8.3",
                    limit_state="Nua/φNn + Vua/φVn ≤ 1.2",
                    demand=total,
                    capacity=1.2,
                    ratio=total / 1.2,
                )
            )
    s_min = 4 * da
    if inp.rod_gauge < s_min or (g.n_y > 1 and inp.rod_pitch < s_min):
        warnings.append(f"ACI 17.9.2: rod spacing < 4da = {s_min:.0f} mm (cast-in, not torqued)")
    if inp.cracked:
        notes.append("Cracked concrete assumed (ψc,N = ψc,P = ψc,V = 1.0)")
    notes += [
        (
            f"ACI 318-19 Ch. 17: hef used = {aci.effective_hef(g):.0f} mm (17.6.2.1.2); "
            f"edge distances cB = {g.cx:.0f} mm, cN = {g.cy:.0f} mm"
        ),
        (
            "ACI: normal-weight concrete (λa = 1.0); F1554 rods taken as ductile steel elements "
            "(ACI 2.3: elongation ≥ 14 %, reduction of area ≥ 30 %), confirm from the mill "
            "certificate"
        ),
        "ACI: Ase from R17.6.1.2 with the ISO 261 coarse thread pitch",
        (
            "Abrg is the net bearing area of the nut or head: enter the value of the actual "
            "nut / washer plate"
        ),
        "ACI 17.10 (structures in Seismic Design Category C to F) is not included",
    ]
