"""Single-plate shear connection (shear tab): one vertical line of bolts
through the beam web, plate fillet-welded on both sides to the support.

Analysis (rational, conservative; the AISC Manual tables are not used):

* Bolts: elastic method for an eccentric bolt line with e = a, the distance
  from the weld line to the bolt line. Each bolt takes V/n down plus the
  moment V·a in proportion to its distance from the bolt group centre.
  A bolt's strength is the lesser of shear (J3.7) and bearing / tearout
  (J3.11a) on the plate and on the beam web, with the clear distance lc
  taken as the least edge or hole-to-hole distance in any direction.
* The weld is also designed for V and V·a (elastic, kds = 1.0).
* Plate: shear yielding and rupture (J4.2), block shear (J4.3, Ubs = 1),
  flexural yielding (F11-1) and flexural rupture (Fu·Znet, J4.5 limit
  state) at the bolt line under V·a.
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
    material,
    result,
)


class ShearTabInput(StrictInput):
    method: Literal["LRFD", "ASD"] = "LRFD"
    shear: float = Field(gt=0, description="required shear V, N")
    bolt: str = "M20"
    bolt_group: Literal["A307", "120", "144", "150", "200"] = "120"
    threads_excluded: bool = False
    bolts: int = Field(default=3, ge=2, le=12, description="bolts in the vertical line")
    pitch: float = Field(default=75.0, gt=0, description="mm")
    edge_vertical: float = Field(default=40.0, gt=0, description="plate top / bottom edge, mm")
    edge_plate: float = Field(default=40.0, gt=0, description="plate edge beyond the bolt line, mm")
    edge_beam: float = Field(default=40.0, gt=0, description="beam end to bolt line, mm")
    weld_to_bolts: float = Field(default=75.0, gt=0, description="a: weld line to bolt line, mm")
    plate_thickness: float = Field(default=10.0, gt=0)
    plate_material: str = "A572-50"
    beam_web: float = Field(gt=0, description="beam web thickness tw, mm")
    beam_material: str = "A992"
    support_thickness: float = Field(gt=0, description="thickness of the support element, mm")
    weld: float = Field(default=6.0, gt=0, description="fillet leg w, mm (both sides)")
    fexx: float = Field(default=j.FEXX_E70, gt=0, description="MPa")
    deformation_considered: bool = True


def design_shear_tab(inp: ShearTabInput) -> ConnectionResult:
    bolt = j.BOLT_SIZES.get(inp.bolt)
    if bolt is None:
        raise ConnectionError(f"Unknown bolt size {inp.bolt!r}")
    pl = material(inp.plate_material)
    bm = material(inp.beam_material)
    m = inp.method
    n, s, t = inp.bolts, inp.pitch, inp.plate_thickness
    a, V = inp.weld_to_bolts, inp.shear
    d, dh = bolt.d, bolt.hole
    dn = j.net_hole_width(dh)
    lp = (n - 1) * s + 2 * inp.edge_vertical
    checks: list[ConnectionCheck] = []
    warnings: list[str] = []

    # bolt forces, elastic method
    ys = [(i - (n - 1) / 2) * s for i in range(n)]
    sum_y2 = sum(y * y for y in ys)
    fv = V / n
    fh = V * a * max(abs(y) for y in ys) / sum_y2
    r_bolt = math.hypot(fv, fh)

    _fnt, fnv = j.bolt_stresses(inp.bolt_group, inp.threads_excluded)
    shear = j.bolt_shear(d, fnv)
    lc_plate = min(inp.edge_vertical - dh / 2, inp.edge_plate - dh / 2, s - dh)
    lc_beam = min(inp.edge_beam - dh / 2, s - dh)
    bear_p = j.bearing_tearout(d, t, pl.Fu, lc_plate, inp.deformation_considered)
    bear_b = j.bearing_tearout(d, inp.beam_web, bm.Fu, lc_beam, inp.deformation_considered)
    per_bolt = min((shear, bear_p, bear_b), key=lambda x: x.available(m))
    checks.append(
        check(
            "bolts",
            r_bolt,
            per_bolt,
            m,
            {
                "Rv": fv,
                "Rh": fh,
                "e": a,
                "shear": shear.available(m),
                "plate": bear_p.available(m),
                "beam web": bear_b.available(m),
            },
        )
    )

    # plate in shear, block shear
    checks.append(check("plate_shear_yielding", V, j.shear_yielding(lp * t, pl.Fy), m))
    checks.append(check("plate_shear_rupture", V, j.shear_rupture((lp - n * dn) * t, pl.Fu), m))
    agv = (lp - inp.edge_vertical) * t
    anv = agv - (n - 0.5) * dn * t
    ant = (inp.edge_plate - dn / 2) * t
    checks.append(check("plate_block_shear", V, j.block_shear(agv, anv, ant, pl.Fy, pl.Fu), m))

    # plate flexure at the bolt line
    mu = V * a
    checks.append(check("plate_flexural_yielding", mu, j.plate_flexure_yielding(t, lp, pl.Fy), m))
    znet = t * lp**2 / 4 - sum(dn * t * abs(y) for y in ys)
    rup = j.Strength(pl.Fu * znet, 0.75, 2.00, "J4.5, Fu·Znet", "flexural rupture", {"Znet": znet})
    checks.append(check("plate_flexural_rupture", mu, rup, m))
    if a * lp / t**2 > 0.08 * j.E / pl.Fy:
        warnings.append(
            "F11.2(a): Lb·d/t² > 0.08E/Fy, lateral-torsional buckling of the plate is not "
            "checked; use a thicker plate or brace it"
        )

    # weld, both sides, V and V·a, elastic
    unit = j.fillet_strength(inp.weld, 1.0, inp.fexx)
    f_line = math.hypot(V / (2 * lp), mu / (2 * lp**2 / 6))
    w_check = check("weld", f_line, unit, m, {"length": lp, "w": inp.weld})
    w_check.details.pop("le", None)
    checks.append(w_check)

    # detailing
    warnings += j.detailing(
        d, dh, s, {"plate vertical": inp.edge_vertical, "plate horizontal": inp.edge_plate}, t, bolt
    )
    warnings += j.detailing(d, dh, 0.0, {"beam web": inp.edge_beam}, inp.beam_web, bolt)
    wmin = j.fillet_min_size(min(t, inp.support_thickness))
    if inp.weld < wmin:
        warnings.append(f"Table J2.4: fillet {inp.weld:g} mm < minimum {wmin:g} mm")

    notes = [
        "Bolts and weld each designed for V and the moment V·a (elastic method, conservative)",
        "Bolt strength = lesser of shear (J3.7) and bearing / tearout on plate and beam web (J3.11a)",
        f"Plate {lp:.0f} × {t:g} mm, {pl.id}; bolts {bolt.name} Group {inp.bolt_group}"
        + (" (threads excluded)" if inp.threads_excluded else " (threads included)"),
        (
            "Beam web block shear applies to coped beams only and is not checked; the beam web "
            "shear and the support (column or girder web) are checked with the members"
        ),
    ]
    return result("shear_tab", m, checks, warnings, notes, geometry={"plate_depth": lp, "e": a})
