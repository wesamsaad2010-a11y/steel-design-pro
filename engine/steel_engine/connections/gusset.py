"""Bolted brace-to-gusset connection under axial force, gusset fillet-welded
to the supporting member.

* Bolts in lines parallel to the force (``lines`` across, ``bolts_per_line``
  along it). Each bolt's strength is the lesser of shear (J3.7) and bearing /
  tearout on the gusset and on the brace element (J3.11a), summed over the
  group (J3.7 user note). Slip (J3.9) is checked when slip-critical.
* Gusset: Whitmore width (30° spread from the first bolt row, Commentary
  J4.1), tensile yielding and rupture (J4.1, U = 1 for a plate, D3 case 1),
  block shear (J4.3) on the gusset and the brace element, compression (J4.4)
  of the Whitmore section with Lc = K·L given by the engineer.
* Weld of the gusset: two fillets, kds from J2-5 for the angle between the
  force and the weld (linear weld group loaded through its centre).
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


class GussetInput(StrictInput):
    method: Literal["LRFD", "ASD"] = "LRFD"
    tension: float = Field(default=0.0, ge=0, description="required axial tension, N")
    compression: float = Field(default=0.0, ge=0, description="required axial compression, N")
    bolt: str = "M20"
    bolt_group: Literal["A307", "120", "144", "150", "200"] = "120"
    threads_excluded: bool = False
    shear_planes: int = Field(default=1, ge=1, le=2)
    slip_critical: bool = False
    surface: Literal["A", "B"] = "A"
    lines: int = Field(default=2, ge=1, le=6, description="bolt lines across the force")
    bolts_per_line: int = Field(default=3, ge=1, le=12)
    gauge: float = Field(default=70.0, gt=0, description="spacing between lines, mm")
    pitch: float = Field(default=70.0, gt=0, description="spacing along the force, mm")
    edge_end: float = Field(
        default=40.0, gt=0, description="gusset: last bolt to the gusset edge along the force, mm"
    )
    edge_side: float = Field(
        default=40.0, gt=0, description="outer line to the side edge, mm (one line only)"
    )
    gusset_thickness: float = Field(default=12.0, gt=0)
    gusset_material: str = "A572-50"
    gusset_width: float | None = Field(
        default=None, gt=0, description="limits the Whitmore width, mm"
    )
    unbraced_length: float = Field(default=150.0, gt=0, description="L for J4.4, mm")
    k_factor: float = Field(default=1.0, gt=0)
    brace_thickness: float = Field(gt=0, description="connected brace element t, mm")
    brace_material: str = "A36"
    brace_edge_end: float = Field(default=40.0, gt=0, description="brace end to its first bolt, mm")
    weld: float = Field(default=8.0, gt=0, description="fillet leg, both sides, mm")
    weld_length: float = Field(gt=0, description="weld length on each side, mm")
    weld_angle: float = Field(default=0.0, ge=0, le=90, description="force to weld axis, degrees")
    support_thickness: float = Field(gt=0, description="mm")
    fexx: float = Field(default=j.FEXX_E70, gt=0)
    deformation_considered: bool = True


def _block(
    n_lines: int, n_per: int, g: float, s: float, e_end: float, e_side: float, dn: float, t: float
) -> tuple[float, float, float]:
    length = e_end + (n_per - 1) * s
    if n_lines >= 2:
        agv = 2 * length * t
        anv = agv - 2 * (n_per - 0.5) * dn * t
        ant = ((n_lines - 1) * g - (n_lines - 1) * dn) * t
    else:
        agv = length * t
        anv = agv - (n_per - 0.5) * dn * t
        ant = (e_side - dn / 2) * t
    return agv, anv, ant


def design_gusset(inp: GussetInput) -> ConnectionResult:
    bolt = j.BOLT_SIZES.get(inp.bolt)
    if bolt is None:
        raise ConnectionError(f"Unknown bolt size {inp.bolt!r}")
    if inp.tension == 0 and inp.compression == 0:
        raise ConnectionError("Enter a tension or compression force")
    gm, bm = material(inp.gusset_material), material(inp.brace_material)
    m = inp.method
    d, dh = bolt.d, bolt.hole
    dn = j.net_hole_width(dh)
    nl, npl, g, s, t = inp.lines, inp.bolts_per_line, inp.gauge, inp.pitch, inp.gusset_thickness
    nb = nl * npl
    p = max(inp.tension, inp.compression)
    checks: list[ConnectionCheck] = []
    warnings: list[str] = []

    # bolt group: per-bolt lesser of shear and bearing / tearout, summed
    _fnt, fnv = j.bolt_stresses(inp.bolt_group, inp.threads_excluded)
    long_joint = (npl - 1) * s > 950
    shear = j.bolt_shear(d, fnv, inp.shear_planes, long_joint)

    def group(t_el: float, fu: float, e_end: float) -> tuple[float, float]:
        end = j.bearing_tearout(d, t_el, fu, e_end - dh / 2, inp.deformation_considered)
        inner = j.bearing_tearout(d, t_el, fu, s - dh, inp.deformation_considered)
        sh = shear.available(m)
        total = nl * (min(sh, end.available(m)) + (npl - 1) * min(sh, inner.available(m)))
        return total, min(end.available(m), inner.available(m))

    cap_g, bear_g = group(t, gm.Fu, inp.edge_end)
    cap_b, bear_b = group(inp.brace_thickness, bm.Fu, inp.brace_edge_end)
    cap = min(cap_g, cap_b)
    gov = j.Strength(
        cap / (0.75 if m == "LRFD" else 0.5),
        0.75,
        2.00,
        "J3.7 and J3.11a (sum of the lesser per bolt)",
        "bolt shear, bearing and tearout",
    )
    checks.append(
        check(
            "bolt_group",
            p,
            gov,
            m,
            {
                "bolts": nb,
                "shear per bolt": shear.available(m),
                "gusset bearing": bear_g,
                "brace bearing": bear_b,
            },
        )
    )
    if long_joint:
        warnings.append("Table J3.2 note [c]: pattern longer than 950 mm, Fnv × 0.833")
    if inp.slip_critical:
        if bolt.tb_120 is None or inp.bolt_group not in ("120", "150", "144"):
            raise ConnectionError("Slip-critical bolts must be Group 120, 144 or 150")
        tb = bolt.tb_120 if inp.bolt_group == "120" else bolt.tb_150
        assert tb is not None
        slip = j.slip_resistance(tb, "standard", inp.surface, inp.shear_planes, method=m)
        checks.append(check("slip", p / nb, slip, m))

    # Whitmore section
    lconn = (npl - 1) * s
    lw = (nl - 1) * g + 2 * lconn * math.tan(math.radians(30))
    if inp.gusset_width is not None:
        lw = min(lw, inp.gusset_width)
    if inp.tension > 0:
        checks.append(
            check(
                "gusset_tension_yielding",
                inp.tension,
                j.tension_yielding(lw * t, gm.Fy),
                m,
                {"Lw": lw},
            )
        )
        an = (lw - nl * dn) * t
        checks.append(
            check(
                "gusset_tension_rupture", inp.tension, j.tension_rupture(an, gm.Fu), m, {"Lw": lw}
            )
        )
        agv, anv, ant = _block(nl, npl, g, s, inp.edge_end, inp.edge_side, dn, t)
        checks.append(
            check("gusset_block_shear", inp.tension, j.block_shear(agv, anv, ant, gm.Fy, gm.Fu), m)
        )
        agv, anv, ant = _block(
            nl, npl, g, s, inp.brace_edge_end, inp.edge_side, dn, inp.brace_thickness
        )
        checks.append(
            check("brace_block_shear", inp.tension, j.block_shear(agv, anv, ant, bm.Fy, bm.Fu), m)
        )
    if inp.compression > 0:
        r = t / math.sqrt(12)
        lc = inp.k_factor * inp.unbraced_length
        checks.append(
            check(
                "gusset_compression",
                inp.compression,
                j.compression_element(lw * t, gm.Fy, lc, r),
                m,
                {"Lw": lw, "Lc": lc},
            )
        )

    # weld of the gusset to the support (two fillets)
    weld = j.fillet_strength(inp.weld, inp.weld_length, inp.fexx, inp.weld_angle)
    w2 = j.Strength(
        2 * weld.nominal, weld.phi, weld.omega, weld.clause, weld.limit_state, weld.details
    )
    checks.append(check("weld", p, w2, m, {"w": inp.weld, "length": inp.weld_length}))

    warnings += j.detailing(
        d, dh, s, {"gusset end": inp.edge_end, "brace end": inp.brace_edge_end}, t, bolt
    )
    if nl >= 2 and g - dh < d:
        warnings.append("J3.4: clear distance between bolt lines < d")
    if nl == 1:
        warnings += j.detailing(d, dh, 0.0, {"gusset side": inp.edge_side}, t, bolt)
    wmin = j.fillet_min_size(min(t, inp.support_thickness))
    if inp.weld < wmin:
        warnings.append(f"Table J2.4: fillet {inp.weld:g} mm < minimum {wmin:g} mm")
    if inp.weld_length < 4 * inp.weld:
        warnings.append("J2.2b(c): weld length < 4 × weld size")

    notes = [
        f"Whitmore width Lw = {lw:.0f} mm (30° spread, Commentary J4.1)",
        (
            "Compression of the gusset uses Lc = K·L as entered (J4.4); see AISC Design Guide 29 "
            "for K and L of corner gussets"
        ),
        "Brace member strength (net section with shear lag, Table D3.1) is checked with the member",
        (
            "Gusset interface forces from a uniform force method analysis are not computed: the weld "
            "takes the brace force only"
        ),
    ]
    return result("gusset", m, checks, warnings, notes, geometry={"Lw": lw, "bolts": nb})
