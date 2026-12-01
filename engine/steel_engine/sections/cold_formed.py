"""Gross properties of cold-formed lipped C and Z sections.

Computed with a finite-element section analysis of the exact geometry
(rounded corners) using the sectionproperties library (MIT licence). The
results are cross-checked in tests against independent closed-form results:
thin-walled theory for J and, for sharp-cornered channels, AISC Design Guide 9
formulas for Cw and the shear-centre offset.

These are gross-section properties. AISI S100-24 effective section properties
(local and distortional buckling) are calculated in the design phase.
"""

from __future__ import annotations

import math
from functools import lru_cache

from sectionproperties.analysis.section import Section
from sectionproperties.pre.library.steel_sections import cee_section, zed_section

from steel_engine.model.elements import ColdFormedSection
from steel_engine.sections.properties import SectionProperties

_N_R = 8  # points per bend


def _label(sec: ColdFormedSection) -> str:
    shape = "C" if sec.kind == "cf_lipped_c" else "Z"
    return sec.name or f"{shape}{sec.D:g}x{sec.B:g}x{sec.lip:g}x{sec.t:g}"


@lru_cache(maxsize=512)
def _analyse(kind: str, D: float, B: float, lip: float, t: float, R: float) -> SectionProperties:
    r_out = R + t
    if kind == "cf_lipped_c":
        geom = cee_section(d=D, b=B, l=lip, t=t, r_out=r_out, n_r=_N_R)
    else:
        geom = zed_section(d=D, b_l=B, b_r=B, l=lip, t=t, r_out=r_out, n_r=_N_R)
    geom.create_mesh(mesh_sizes=[t * t])
    s = Section(geometry=geom)
    s.calculate_geometric_properties()
    s.calculate_warping_properties()
    s.calculate_plastic_properties()

    ixx, iyy, ixy = s.get_ic()
    i11, i22 = s.get_ip()
    sx_plus, sx_minus, sy_plus, sy_minus = s.get_z()
    zx, zy = s.get_s()
    rx, ry = s.get_rc()
    cx, cy = s.get_c()
    scx, scy = s.get_sc()
    area = s.get_area()
    return SectionProperties(
        designation=_label(ColdFormedSection(kind=kind, id="x", D=D, B=B, lip=lip, t=t, R=R)),  # type: ignore[arg-type]
        shape_type="CF_LIPPED_C" if kind == "cf_lipped_c" else "CF_LIPPED_Z",
        source="Calculated: FE section analysis of exact geometry (sectionproperties), gross section",
        validated=True,
        A=area,
        d=D,
        bf=B,
        tw=t,
        tf=t,
        Ix=ixx,
        Iy=iyy,
        Sx=min(sx_plus, sx_minus),
        Sy=min(sy_plus, sy_minus),
        Zx=zx,
        Zy=zy,
        rx=rx,
        ry=ry,
        J=s.get_j(),
        Cw=s.get_gamma(),
        Ixy=ixy,
        I1=i11,
        I2=i22,
        principal_angle_deg=s.get_phi(),
        x0=scx - cx,
        y0=scy - cy,
        weight_per_m=area * 1e-6 * 7849.05,  # gross area x steel density (490 lb/ft^3)
    )


def cold_formed_properties(sec: ColdFormedSection) -> SectionProperties:
    props = _analyse(sec.kind, sec.D, sec.B, sec.lip, sec.t, sec.R)
    if sec.name:
        props = props.model_copy(update={"designation": sec.name})
    return props


def thin_walled_J(sec: ColdFormedSection) -> float:
    """Saint-Venant constant from the developed centreline length, sum(L t^3/3)."""
    r_c = sec.R + sec.t / 2
    straight = (sec.D - 2 * (sec.R + sec.t)) + 2 * (sec.B - 2 * (sec.R + sec.t))
    bends = 2
    if sec.lip:
        straight += 2 * (sec.lip - (sec.R + sec.t))
        bends = 4
    length = straight + bends * (math.pi / 2) * r_c
    return length * sec.t**3 / 3
