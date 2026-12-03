"""Extended end-plate moment connection: AISC Design Guide 4, 2nd edition
(Murray and Sumner), thick-plate procedure of Chapter 3, with the limit
states of AISC 360-22 Chapter J where the guide refers to them.

Configurations: four-bolt unstiffened (4E), four-bolt stiffened (4ES) and
eight-bolt stiffened (8ES). The beam (rafter) end plate is bolted either to a
column flange (knee) or to an identical end plate (splice, e.g. at the ridge).

Beam side (DG4 Section 3.1):
* bolt rupture without prying, Eq. 3.7 / 3.8 with Pt = Ft·Ab (Eq. 3.9);
* end plate yielding, thick plate: φb·Fyp·tp²·Yp ≥ 1.11·φ·Mnp (Eq. 3.10),
  Yp from Tables 3.1 to 3.3;
* shear yielding and rupture of the extended part (4E, Eq. 3.12, 3.13);
* end plate stiffener thickness and local buckling (Eq. 3.15, 3.16);
* compression-side bolt shear (Eq. 3.17) and bearing / tearout (Eq. 3.18);
* flange and web welds to the end plate (Step 13).

Column side (DG4 Section 3.2): flange yielding with Yc from Tables 3.4 / 3.5
(Eq. 3.20), web local yielding (Eq. 3.24), web buckling (Eq. 3.26 / J10-8),
web crippling (Eq. 3.29 to 3.31 / J10-4, J10-5) and panel-zone shear (J10.6).

DG4 is written for LRFD. ASD uses the Ω of AISC 360 that pairs with each φ
(0.75 → 2.00, 0.90 → 1.67, 1.00 → 1.50); this conversion is NOT VALIDATED
against a published ASD example.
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
from steel_engine.core.units import MM_PER_INCH

Config = Literal["4E", "4ES", "8ES"]

# DG4 Table 3.7, range of tested parameters (monotonic tests), inches:
# (4E max, 4E min, 4ES max, 4ES min, 8ES max, 8ES min); None = not applicable
_TABLE_3_7: dict[str, tuple[float | None, ...]] = {
    "tp": (2.25, 0.375, 1.375, 0.375, 2.50, 0.75),
    "bp": (10.625, 5.00, 10.625, 8.00, 15.0, 9.00),
    "g": (7.00, 2.50, 6.00, 2.75, 6.00, 5.00),
    "pf": (4.50, 1.25, 5.375, 1.00, 2.00, 1.375),
    "pb": (None, None, None, None, 3.75, 2.75),
    "d": (63.875, 10.0, 24.0, 13.75, 36.0, 18.375),
    "tf": (1.00, 0.25, 0.75, 0.375, 1.00, 0.625),
    "bf": (10.25, 4.00, 9.00, 6.00, 12.25, 7.625),
    "db": (1.25, 0.50, 1.25, 0.625, 1.25, 0.875),
}


class EndPlateInput(StrictInput):
    method: Literal["LRFD", "ASD"] = "LRFD"
    configuration: Config = "4E"
    moment: float = Field(gt=0, description="required moment at the column face, N·mm")
    shear: float = Field(default=0.0, ge=0, description="required shear, N")
    # beam (rafter) at the connection
    beam_depth: float = Field(gt=0, description="d, mm")
    beam_flange_width: float = Field(gt=0, description="bf, mm")
    beam_flange_thickness: float = Field(gt=0, description="tf, mm")
    beam_web: float = Field(gt=0, description="tw, mm")
    beam_material: str = "A572-50"
    # end plate and bolts
    plate_width: float = Field(gt=0, description="bp, mm")
    plate_thickness: float = Field(gt=0, description="tp, mm")
    plate_material: str = "A572-50"
    bolt: str = "M20"
    bolt_group: Literal["A307", "120", "144", "150", "200"] = "120"
    threads_excluded: bool = False
    gauge: float = Field(gt=0, description="g, mm")
    pf_outer: float = Field(gt=0, description="pfo, flange to outer bolt row, mm")
    pf_inner: float = Field(gt=0, description="pfi, flange to inner bolt row, mm")
    edge: float = Field(gt=0, description="de, outer bolt row to plate edge, mm")
    pb: float = Field(default=0.0, ge=0, description="8ES: spacing of the two rows, mm")
    stiffener_thickness: float = Field(default=0.0, ge=0, description="4ES / 8ES, mm")
    stiffener_material: str = "A572-50"
    # welds
    flange_weld: float = Field(default=0.0, ge=0, description="fillet leg, 0 = CJP groove, mm")
    web_weld: float = Field(gt=0, description="fillet leg both sides, mm")
    fexx: float = Field(default=j.FEXX_E70, gt=0)
    # support
    support: Literal["column", "splice"] = "column"
    column_depth: float = Field(default=0.0, ge=0, description="dc, mm")
    column_flange_width: float = Field(default=0.0, ge=0, description="bfc, mm")
    column_flange_thickness: float = Field(default=0.0, ge=0, description="tfc, mm")
    column_web: float = Field(default=0.0, ge=0, description="twc, mm")
    column_k: float = Field(
        default=0.0, ge=0, description="kc, flange face to web toe of fillet or weld, mm"
    )
    column_material: str = "A572-50"
    column_stiffened: bool = False
    column_stiffener_thickness: float = Field(default=0.0, ge=0, description="ts, mm")
    near_column_top: bool = False
    column_axial: float = Field(default=0.0, ge=0, description="Pr in the column, N")


def _phi_pair(phi: float) -> float:
    return {0.75: 2.00, 0.90: 1.67, 1.00: 1.50}[phi]


def _s(name: str, rn: float, phi: float, clause: str, limit: str, **d: float) -> j.Strength:
    return j.Strength(rn, phi, _phi_pair(phi), clause, limit, dict(d))


def effective_width(inp: EndPlateInput) -> float:
    """DG4 2.1 assumption 5: effective end-plate width not greater than bf + 1 in."""
    return min(inp.plate_width, inp.beam_flange_width + MM_PER_INCH)


def bolt_heights(inp: EndPlateInput) -> list[float]:
    """h0, h1 (4E, 4ES) or h1..h4 (8ES): bolt rows to the centre of the
    compression flange, DG4 Figure 3.1."""
    d, tf = inp.beam_depth, inp.beam_flange_thickness
    outer = d - tf / 2 + inp.pf_outer
    inner = d - 1.5 * tf - inp.pf_inner
    if inp.configuration == "8ES":
        return [outer + inp.pb, outer, inner, inner - inp.pb]
    return [outer, inner]


def plate_yield_parameter(inp: EndPlateInput) -> tuple[float, float, str]:
    """Yp from DG4 Table 3.1 / 3.2 / 3.3; returns (Yp, s, case)."""
    bp, g, de, pb = effective_width(inp), inp.gauge, inp.edge, inp.pb
    pfo = inp.pf_outer
    s = 0.5 * math.sqrt(bp * g)
    pfi = min(inp.pf_inner, s)  # Note: if pfi > s, use pfi = s
    h = bolt_heights(inp)
    if inp.configuration == "4E":
        h0, h1 = h
        yp = bp / 2 * (h1 * (1 / pfi + 1 / s) + h0 * (1 / pfo) - 0.5) + 2 / g * (h1 * (pfi + s))
        return yp, s, "Table 3.1"
    if inp.configuration == "4ES":
        h0, h1 = h
        if de <= s:
            yp = bp / 2 * (h1 * (1 / pfi + 1 / s) + h0 * (1 / pfo + 1 / (2 * s))) + 2 / g * (
                h1 * (pfi + s) + h0 * (de + pfo)
            )
            return yp, s, "Table 3.2 case 1 (de ≤ s)"
        yp = bp / 2 * (h1 * (1 / pfi + 1 / s) + h0 * (1 / s + 1 / pfo)) + 2 / g * (
            h1 * (pfi + s) + h0 * (s + pfo)
        )
        return yp, s, "Table 3.2 case 2 (de > s)"
    h1, h2, h3, h4 = h
    if de <= s:
        a, b, case = 1 / (2 * de), de, "Table 3.3 case 1 (de ≤ s)"
    else:
        a, b, case = 1 / s, s, "Table 3.3 case 2 (de > s)"
    yp = (
        bp / 2 * (h1 * a + h2 / pfo + h3 / pfi + h4 / s)
        + 2
        / g
        * (
            h1 * (b + pb / 4)
            + h2 * (pfo + 3 * pb / 4)
            + h3 * (pfi + pb / 4)
            + h4 * (s + 3 * pb / 4)
            + pb**2
        )
        + g
    )
    return yp, s, case


def column_yield_parameter(inp: EndPlateInput, stiffened: bool) -> tuple[float, str]:
    """Yc from DG4 Table 3.4 (4E, 4ES) or Table 3.5 (8ES)."""
    bfc, g, pb = inp.column_flange_width, inp.gauge, inp.pb
    s = 0.5 * math.sqrt(bfc * g)
    c = inp.pf_outer + inp.beam_flange_thickness + inp.pf_inner
    h = bolt_heights(inp)
    if stiffened:
        ps = (c - inp.column_stiffener_thickness) / 2
        pso, psi = ps, min(ps, s)  # Note: if psi > s, use psi = s
    if inp.configuration in ("4E", "4ES"):
        h0, h1 = h
        if not stiffened:
            yc = (
                bfc / 2 * (h1 / s + h0 / s)
                + 2 / g * (h1 * (s + 3 * c / 4) + h0 * (s + c / 4) + c**2 / 2)
                + g / 2
            )
            return yc, "Table 3.4 unstiffened"
        yc = bfc / 2 * (h1 * (1 / s + 1 / psi) + h0 * (1 / s + 1 / pso)) + 2 / g * (
            h1 * (s + psi) + h0 * (s + pso)
        )
        return yc, "Table 3.4 stiffened"
    h1, h2, h3, h4 = h
    if not stiffened:
        yc = (
            bfc / 2 * (h1 / s + h4 / s)
            + 2
            / g
            * (h1 * (pb + c / 2 + s) + h2 * (pb / 2 + c / 4) + h3 * (pb / 2 + c / 2) + h4 * s)
            + g / 2
        )
        return yc, "Table 3.5 unstiffened"
    yc = (
        bfc / 2 * (h1 / s + h2 / pso + h3 / psi + h4 / s)
        + 2
        / g
        * (
            h1 * (s + pb / 4)
            + h2 * (pso + 3 * pb / 4)
            + h3 * (psi + pb / 4)
            + h4 * (s + 3 * pb / 4)
            + pb**2
        )
        + g
    )
    return yc, "Table 3.5 stiffened"


def _validate(inp: EndPlateInput) -> None:
    if inp.configuration == "8ES" and inp.pb <= 0:
        raise ConnectionError("8ES needs the spacing pb between the two bolt rows")
    if inp.configuration in ("4ES", "8ES") and inp.stiffener_thickness <= 0:
        raise ConnectionError("4ES and 8ES need the end-plate stiffener thickness")
    if inp.gauge >= inp.plate_width:
        raise ConnectionError("The bolt gauge must be smaller than the plate width")
    if inp.support == "column":
        needed = {
            "column depth": inp.column_depth,
            "column flange width": inp.column_flange_width,
            "column flange thickness": inp.column_flange_thickness,
            "column web": inp.column_web,
            "column k": inp.column_k,
        }
        missing = [k for k, v in needed.items() if v <= 0]
        if missing:
            raise ConnectionError("Column data missing: " + ", ".join(missing))
        if inp.column_stiffened and inp.column_stiffener_thickness <= 0:
            raise ConnectionError("Enter the thickness of the column stiffeners")


def _limits(inp: EndPlateInput) -> list[str]:
    col = {"4E": 0, "4ES": 2, "8ES": 4}[inp.configuration]
    bolt = j.BOLT_SIZES[inp.bolt]
    values = {
        "tp": inp.plate_thickness,
        "bp": inp.plate_width,
        "g": inp.gauge,
        "pf": max(inp.pf_outer, inp.pf_inner),
        "pb": inp.pb,
        "d": inp.beam_depth,
        "tf": inp.beam_flange_thickness,
        "bf": inp.beam_flange_width,
        "db": bolt.d,
    }
    out = []
    for key, lim in _TABLE_3_7.items():
        hi, lo = lim[col], lim[col + 1]
        if hi is None or lo is None:
            continue
        v = values[key] / MM_PER_INCH
        if key == "pf":
            vmin = min(inp.pf_outer, inp.pf_inner) / MM_PER_INCH
            if vmin < lo or v > hi:
                out.append(
                    f"DG4 Table 3.7: pf outside the tested range {lo:g}–{hi:g} in. "
                    f"({lo * MM_PER_INCH:.0f}–{hi * MM_PER_INCH:.0f} mm)"
                )
            continue
        if v < lo or v > hi:
            out.append(
                f"DG4 Table 3.7: {key} = {values[key]:.0f} mm outside the tested range "
                f"{lo * MM_PER_INCH:.0f}–{hi * MM_PER_INCH:.0f} mm"
            )
    return out


def design_end_plate(inp: EndPlateInput) -> ConnectionResult:
    bolt = j.BOLT_SIZES.get(inp.bolt)
    if bolt is None:
        raise ConnectionError(f"Unknown bolt size {inp.bolt!r}")
    _validate(inp)
    m = inp.method
    pm, bm, sm = (
        material(inp.plate_material),
        material(inp.beam_material),
        material(inp.stiffener_material),
    )
    db, dh = bolt.d, bolt.hole
    d, tf, tw, bf = inp.beam_depth, inp.beam_flange_thickness, inp.beam_web, inp.beam_flange_width
    tp, bp = inp.plate_thickness, effective_width(inp)
    stiffened_plate = inp.configuration != "4E"
    nb_comp = 8 if inp.configuration == "8ES" else 4
    checks: list[ConnectionCheck] = []
    warnings: list[str] = []
    notes: list[str] = []
    not_checked: list[str] = []

    # bolt rupture, no prying (Eq. 3.7 - 3.9)
    fnt, fnv = j.bolt_stresses(inp.bolt_group, inp.threads_excluded)
    pt = fnt * j.bolt_area(db)
    h = bolt_heights(inp)
    mnp = 2 * pt * sum(h)
    bolt_rupture = _s(
        "bolts",
        mnp,
        0.75,
        "DG4 Eq. 3.7 / 3.8, Pt = Ft·Ab (Eq. 3.9), Ft = Fnt Table J3.2",
        "bolt tension rupture, no prying",
        Pt=pt,
    )
    checks.append(check("bolt_rupture", inp.moment, bolt_rupture, m, {"Mnp": mnp}))
    mnp_avail = bolt_rupture.available(m)

    # end plate yielding, thick plate (Eq. 3.10)
    yp, s, case = plate_yield_parameter(inp)
    if inp.pf_inner > s:
        notes.append(f"pfi = {inp.pf_inner:g} mm > s = {s:.1f} mm: pfi = s used (DG4)")
    plate = _s(
        "plate",
        pm.Fy * tp**2 * yp,
        0.90,
        f"DG4 Eq. 3.10, {case}",
        "end-plate yielding (thick plate: φMpl ≥ 1.11φMnp)",
        Yp=yp,
        s=s,
    )
    checks.append(check("end_plate_yielding", 1.11 * mnp_avail, plate, m, {"Yp": yp}))
    tp_req = math.sqrt(1.11 * mnp_avail / plate.available(m) * tp**2)

    # beam flange force (Eq. 3.11)
    ffu = inp.moment / (d - tf)

    # extended part of an unstiffened plate (Eq. 3.12, 3.13)
    if not stiffened_plate:
        checks.append(
            check(
                "extension_shear_yielding",
                ffu / 2,
                _s("ext", 0.6 * pm.Fy * bp * tp, 0.90, "DG4 Eq. 3.12", "shear yielding"),
                m,
            )
        )
        an = (bp - 2 * j.net_hole_width(dh)) * tp
        checks.append(
            check(
                "extension_shear_rupture",
                ffu / 2,
                _s("ext", 0.6 * pm.Fu * an, 0.75, "DG4 Eq. 3.13", "shear rupture", An=an),
                m,
            )
        )
    else:
        # end-plate stiffener (Eq. 3.15, 3.16)
        ts = inp.stiffener_thickness
        hst = inp.pf_outer + inp.edge + (inp.pb if inp.configuration == "8ES" else 0.0)
        ts_req = tw * bm.Fy / sm.Fy
        checks.append(
            ConnectionCheck(
                name="stiffener_thickness",
                clause="DG4 Eq. 3.15",
                limit_state="ts ≥ twb·Fyb/Fys",
                demand=ts_req,
                capacity=ts,
                ratio=ts_req / ts,
            )
        )
        limit = 0.56 * math.sqrt(j.E / sm.Fy)
        checks.append(
            ConnectionCheck(
                name="stiffener_buckling",
                clause="DG4 Eq. 3.16",
                limit_state="hst/ts ≤ 0.56√(E/Fys)",
                demand=hst / ts,
                capacity=limit,
                ratio=hst / ts / limit,
            )
        )
        notes.append(
            f"Stiffener height hst = {hst:.0f} mm, length Lst = hst/tan30° = "
            f"{hst / math.tan(math.radians(30)):.0f} mm; DG4: CJP welds when ts > 10 mm "
            "(3/8 in.), fillets otherwise"
        )
        not_checked.append("End-plate stiffener welds: sized by the DG4 detailing rule only")

    # compression-side bolts: shear (Eq. 3.17), bearing / tearout (Eq. 3.18)
    if inp.shear > 0:
        sh = j.bolt_shear(db, fnv)
        checks.append(
            check(
                "bolt_shear",
                inp.shear,
                _s("v", nb_comp * sh.nominal, 0.75, "DG4 Eq. 3.17, J3-1", "bolt shear rupture"),
                m,
                {"bolts": nb_comp},
            )
        )
        c = inp.pf_outer + tf + inp.pf_inner
        out_lc = inp.edge - dh / 2
        if inp.configuration == "8ES":
            rows = [
                min(out_lc, inp.pb - dh),
                min(inp.pb - dh, c - dh),
                min(c - dh, inp.pb - dh),
                inp.pb - dh,
            ]
        else:
            rows = [min(out_lc, c - dh), c - dh]
        rn = sum(2 * j.bearing_tearout(db, tp, pm.Fu, lc).nominal for lc in rows)
        checks.append(
            check(
                "plate_bearing",
                inp.shear,
                _s("b", rn, 0.75, "DG4 Eq. 3.18, J3-6a / J3-6c", "bearing / tearout on end plate"),
                m,
            )
        )
        notes.append(
            "Tearout of the compression bolts uses the smaller clear distance on either side "
            "of each row, so the result holds for either direction of shear"
        )
        if inp.support == "column":
            cm = material(inp.column_material)
            rc = nb_comp * 2.4 * db * inp.column_flange_thickness * cm.Fu
            checks.append(
                check(
                    "column_flange_bearing",
                    inp.shear,
                    _s("b", rc, 0.75, "DG4 Eq. 3.19, J3-6a", "bearing on column flange"),
                    m,
                )
            )

    # welds of the beam to the end plate (Step 13)
    if inp.flange_weld > 0:
        f_weld = max(ffu, 0.6 * bm.Fy * bf * tf)
        lw = bf + (bf - tw)
        checks.append(
            check(
                "flange_weld",
                f_weld,
                j.fillet_strength(inp.flange_weld, lw, inp.fexx, 90.0),
                m,
                {"length": lw},
            )
        )
        notes.append(
            "Flange weld force = max(Ffu, 0.6·Fy·Afb), DG4 recommendation for wind and "
            "low-seismic design; fillets on both faces of the flange"
        )
        wmin = j.fillet_min_size(min(tf, tp))
        if inp.flange_weld < wmin:
            warnings.append(f"Table J2.4: flange fillet {inp.flange_weld:g} mm < {wmin:g} mm")
    else:
        notes.append("Beam flanges to end plate by CJP groove welds (develop the flange)")
    web_unit = 2 * j.fillet_strength(inp.web_weld, 1.0, inp.fexx).nominal
    checks.append(
        check(
            "web_weld_tension",
            0.6 * bm.Fy * tw,
            _s(
                "w",
                web_unit,
                0.75,
                "DG4 Step 13, J2-4",
                "web weld near tension bolts (develops 0.6·Fy·tw), per mm",
            ),
            m,
        )
    )
    if inp.shear > 0:
        lv = min(d / 2 - tf, d - 2 * tf - inp.pf_inner - 2 * db)
        checks.append(
            check(
                "web_weld_shear",
                inp.shear,
                _s("w", web_unit * lv, 0.75, "DG4 Step 13, J2-4", "web weld in shear"),
                m,
                {"length": lv},
            )
        )
    wmin = j.fillet_min_size(min(tw, tp))
    if inp.web_weld < wmin:
        warnings.append(f"Table J2.4: web fillet {inp.web_weld:g} mm < {wmin:g} mm")

    # column side (Section 3.2)
    geometry: dict[str, float] = {
        "Mnp": mnp,
        "Yp": yp,
        "s": s,
        "tp_req": tp_req,
        "Ffu": ffu,
    }
    if inp.support == "column":
        cm = material(inp.column_material)
        dc, tfc, twc, kc = (
            inp.column_depth,
            inp.column_flange_thickness,
            inp.column_web,
            inp.column_k,
        )
        yc, ccase = column_yield_parameter(inp, inp.column_stiffened)
        geometry["Yc"] = yc
        checks.append(
            check(
                "column_flange_yielding",
                1.11 * mnp_avail,
                _s(
                    "cf",
                    cm.Fy * yc * tfc**2,
                    0.90,
                    f"DG4 Eq. 3.20 / 3.21, {ccase}",
                    "column flange yielding",
                    Yc=yc,
                ),
                m,
                {"Yc": yc},
            )
        )
        if inp.column_stiffened:
            not_checked.append(
                "Column stiffeners (continuity plates) and their welds: AISC Design Guide 13 / "
                "J10.7, J10.8 are not implemented"
            )
        else:
            n_bear = tf + (0.707 * inp.flange_weld if inp.flange_weld > 0 else 0.0)
            ct = 0.5 if inp.near_column_top else 1.0
            checks.append(
                check(
                    "column_web_yielding",
                    ffu,
                    _s(
                        "wy",
                        ct * (6 * kc + n_bear + 2 * tp) * cm.Fy * twc,
                        1.00,
                        "DG4 Eq. 3.24",
                        "column web local yielding",
                        N=n_bear,
                        Ct=ct,
                    ),
                    m,
                )
            )
            hc = dc - 2 * kc
            checks.append(
                check(
                    "column_web_buckling",
                    ffu,
                    j.web_compression_buckling(twc, hc, cm.Fy, inp.near_column_top),
                    m,
                    {"h": hc},
                )
            )
            checks.append(
                check(
                    "column_web_crippling",
                    ffu,
                    j.web_local_crippling(
                        twc, tfc, dc, n_bear, cm.Fy, 0.0 if inp.near_column_top else dc
                    ),
                    m,
                )
            )
            checks[-2].clause = "DG4 Eq. 3.26; " + checks[-2].clause
            checks[-1].clause = "DG4 Eq. 3.29 - 3.31; " + checks[-1].clause
        ag = 2 * inp.column_flange_width * tfc + (dc - 2 * tfc) * twc
        checks.append(
            check(
                "panel_zone",
                ffu,
                j.panel_zone_shear(cm.Fy, dc, twc, inp.column_axial, cm.Fy * ag, m),
                m,
            )
        )
        notes.append(
            "Panel-zone shear taken as the flange force Ffu (column shear above the joint "
            "neglected, conservative)"
        )
    else:
        notes.append("Splice: both end plates identical, so the beam-side checks cover both")

    warnings += j.detailing(
        db,
        dh,
        inp.gauge,
        {"end plate (vertical)": inp.edge, "end plate (side)": (bp - inp.gauge) / 2},
        tp,
        bolt,
    )
    warnings += _limits(inp)
    if inp.plate_width > bp:
        notes.append(
            f"Effective plate width bp = bf + 25.4 mm = {bp:.0f} mm (DG4 2.1, assumption 5)"
        )
    if inp.gauge > bf:
        warnings.append("DG4 2.1 (6): the bolt gauge must not exceed the beam flange width")
    if inp.bolt_group not in ("120", "150"):
        warnings.append("DG4 2.1 (2): procedures valid for A325 / A490 (Group 120 / 150) bolts")
    pf_min = db + (12.7 if db <= MM_PER_INCH + 1e-6 else 19.05)
    if min(inp.pf_inner, inp.pf_outer) < pf_min:
        warnings.append(
            f"DG4 2.1 (3): recommended minimum pitch pf = db + 1/2 in. (3/4 in. above 1 in.) "
            f"= {pf_min:.0f} mm, for wrench clearance"
        )
    if m == "ASD":
        warnings.append(
            "DG4 2nd ed. is LRFD only; the ASD values use the Ω that pairs with each φ "
            "(NOT VALIDATED)"
        )
    notes += [
        f"Ffu = M/(d − tf) = {ffu / 1e3:.1f} kN (Eq. 3.11)",
        f"Required plate thickness tp,req = {tp_req:.1f} mm (Eq. 3.10)",
        (
            "Thick-plate design: bolt forces have no prying. If tp < tp,req the plate is thin; "
            "the thin-plate procedure (DG16) is not implemented"
        ),
        "Axial force in the beam is not included (DG4 covers moment and shear)",
        "DG4 2.1 (1): all bolts pretensioned (Table J3.1); slip-critical not required",
    ]
    return result(
        "end_plate",
        m,
        checks,
        warnings,
        notes,
        not_checked,
        geometry=geometry,
        label=f"AISC Design Guide 4 (2nd ed.) and AISC 360-22, {m}",
    )
