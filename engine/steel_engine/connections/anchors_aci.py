"""Anchorage of cast-in headed anchor rods in concrete, ACI 318-19 (SI)
Chapter 17, for a rectangular rod group concentric in a rectangular
pedestal (column base plates).

Implemented (strength design, factored loads):
* steel strength in tension 17.6.1 and shear 17.7.1 (with 17.7.1.2.1 for
  grout pads);
* concrete breakout in tension 17.6.2 (including the h_ef limit of
  17.6.2.1.2) and in shear 17.7.2 (including 17.7.2.1.2 and ψh,V);
* pullout 17.6.3 (headed rods, Np = 8·Abrg·f'c);
* side-face blowout 17.6.4;
* pryout 17.7.3;
* tension-shear interaction 17.8;
* φ from Table 17.5.3(a) to (c), cast-in anchors.

Assumptions (reported as notes): normal-weight concrete (λa = 1.0), anchor
rods are ductile steel elements, load concentric with the group (ψec = 1),
all shear taken by the row nearest the edge in the direction of the shear
(oversized base-plate holes), seismic provisions of 17.10 not included.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from steel_engine.connections.chapter_j import Strength

LAMBDA_A = 1.0

# ISO 261 coarse thread pitch (mm) for the anchor diameters offered
COARSE_PITCH: dict[float, float] = {
    12.0: 1.75,
    16.0: 2.0,
    20.0: 2.5,
    22.0: 2.5,
    24.0: 3.0,
    27.0: 3.0,
    30.0: 3.5,
    36.0: 4.0,
    42.0: 4.5,
    48.0: 5.0,
    56.0: 5.5,
    64.0: 6.0,
}


def effective_area(da: float) -> float:
    """R17.6.1.2 / R17.7.1.2: Ase = π/4 (da − 0.9743/nt)², nt threads per mm."""
    pitch = COARSE_PITCH.get(round(da, 1))
    if pitch is None:
        raise ValueError(
            "Anchor diameter must be one of " + ", ".join(f"{d:g}" for d in COARSE_PITCH) + " mm"
        )
    return math.pi / 4 * (da - 0.9743 * pitch) ** 2


def _aci(rn: float, phi: float, clause: str, limit: str, **d: float) -> Strength:
    # ACI 318 is strength design only: no ASD safety factor
    return Strength(rn, phi, math.inf, f"ACI 318-19 {clause}", limit, dict(d))


def futa_limited(fya: float, futa: float) -> float:
    """17.6.1.2: futa not more than 1.9fya or 860 MPa."""
    return min(futa, 1.9 * fya, 860.0)


def steel_tension(da: float, fya: float, futa: float) -> Strength:
    ase = effective_area(da)
    return _aci(
        ase * futa_limited(fya, futa),
        0.75,
        "17.6.1.2, Table 17.5.3(a)",
        "anchor steel in tension",
        Ase=ase,
    )


def steel_shear(da: float, fya: float, futa: float, grout_pad: bool) -> Strength:
    """17.7.1.2(b), cast-in headed bolt; × 0.80 with a built-up grout pad."""
    ase = effective_area(da)
    v = 0.6 * ase * futa_limited(fya, futa) * (0.80 if grout_pad else 1.0)
    clause = "17.7.1.2b" + (", 17.7.1.2.1" if grout_pad else "") + ", Table 17.5.3(a)"
    return _aci(v, 0.65, clause, "anchor steel in shear", Ase=ase)


@dataclass(frozen=True)
class Group:
    """n_x anchors across x (spacing sx), n_y along y (spacing sy), centred in
    a concrete section bx × by, embedment hef, member depth ha."""

    n_x: int
    n_y: int
    sx: float
    sy: float
    bx: float
    by: float
    hef: float
    ha: float

    @property
    def n(self) -> int:
        return self.n_x * self.n_y

    @property
    def span_x(self) -> float:
        return (self.n_x - 1) * self.sx

    @property
    def span_y(self) -> float:
        return (self.n_y - 1) * self.sy

    @property
    def cx(self) -> float:
        return (self.bx - self.span_x) / 2

    @property
    def cy(self) -> float:
        return (self.by - self.span_y) / 2


def effective_hef(g: Group) -> float:
    """17.6.2.1.2: anchors less than 1.5hef from three or more edges."""
    edges = [g.cx, g.cx, g.cy, g.cy]
    near = [c for c in edges if c < 1.5 * g.hef]
    if len(near) < 3:
        return g.hef
    smax = max(g.sx if g.n_x > 1 else 0.0, g.sy if g.n_y > 1 else 0.0)
    return min(g.hef, max(max(near) / 1.5, smax / 3))


def breakout_tension(g: Group, fc: float, cracked: bool, supplementary: bool) -> Strength:
    h = effective_hef(g)
    lx = min(g.cx, 1.5 * h) * 2 + g.span_x
    ly = min(g.cy, 1.5 * h) * 2 + g.span_y
    anco = 9 * h**2
    anc = min(lx * ly, g.n * anco)
    cmin = min(g.cx, g.cy)
    psi_ed = 1.0 if cmin >= 1.5 * h else 0.7 + 0.3 * cmin / (1.5 * h)
    psi_c = 1.0 if cracked else 1.25
    if 280 <= h <= 635:
        nb, eq = 3.9 * LAMBDA_A * math.sqrt(fc) * h ** (5 / 3), "17.6.2.2.3"
    else:
        nb, eq = 10 * LAMBDA_A * math.sqrt(fc) * h**1.5, "17.6.2.2.1"
    n = anc / anco * psi_ed * psi_c * nb
    return _aci(
        n,
        0.75 if supplementary else 0.70,
        f"17.6.2.1b, {eq}, Table 17.5.3(b)",
        "concrete breakout in tension",
        hef=h,
        ANc=anc,
        ANco=anco,
        psi_ed_N=psi_ed,
        psi_c_N=psi_c,
        Nb=nb,
    )


def pullout(abrg: float, fc: float, cracked: bool) -> Strength:
    psi = 1.0 if cracked else 1.4
    return _aci(
        psi * 8 * abrg * fc,
        0.70,
        "17.6.3.1, 17.6.3.2.2a, Table 17.5.3(c)",
        "pullout of one anchor",
        Abrg=abrg,
        psi_c_P=psi,
    )


def side_face_blowout(
    g: Group, abrg: float, fc: float, supplementary: bool
) -> tuple[Strength, int] | None:
    """17.6.4 for the anchors along the nearest edge; returns the strength of
    those anchors and their number, or None when hef ≤ 2.5ca1."""
    if g.cx <= g.cy:
        ca1, ca2, along, n_edge, s_edge = g.cx, g.cy, g.n_y, g.n_y, g.span_y
    else:
        ca1, ca2, along, n_edge, s_edge = g.cy, g.cx, g.n_x, g.n_x, g.span_x
    if g.hef <= 2.5 * ca1:
        return None
    nsb = 13 * ca1 * math.sqrt(abrg) * LAMBDA_A * math.sqrt(fc)
    phi = 0.75 if supplementary else 0.70
    if along > 1 and s_edge / max(along - 1, 1) < 6 * ca1:
        n = (1 + s_edge / (6 * ca1)) * nsb
        return _aci(n, phi, "17.6.4.2, Table 17.5.3(b)", "side-face blowout", ca1=ca1), n_edge
    corner = 1.0
    if ca2 < 3 * ca1:
        corner = (1 + min(max(ca2 / ca1, 1.0), 3.0)) / 4
    return (
        _aci(nsb * corner, phi, "17.6.4.1, 17.6.4.1.1", "side-face blowout", ca1=ca1),
        1,
    )


def shear_front_row(g: Group, along_y: bool) -> tuple[float, float, float, int]:
    """ca1, ca2 (each side), spacing extent of the front row and its anchors."""
    if along_y:
        return g.cy, g.cx, g.span_x, g.n_x
    return g.cx, g.cy, g.span_y, g.n_y


def breakout_shear(
    g: Group, fc: float, da: float, along_y: bool, cracked: bool, supplementary: bool
) -> Strength:
    ca1, ca2, s_perp, n_row = shear_front_row(g, along_y)
    if ca2 < 1.5 * ca1 and g.ha < 1.5 * ca1:  # 17.7.2.1.2 narrow member
        smax = s_perp / max(n_row - 1, 1)
        ca1 = min(ca1, max(ca2 / 1.5, g.ha / 1.5, smax / 3))
    width = min(ca2, 1.5 * ca1) * 2 + s_perp
    avc = width * min(1.5 * ca1, g.ha)
    avco = 4.5 * ca1**2
    le = min(g.hef, 8 * da)
    root = LAMBDA_A * math.sqrt(fc) * ca1**1.5
    vb = min(0.6 * (le / da) ** 0.2 * math.sqrt(da) * root, 3.7 * root)
    psi_ed = 1.0 if ca2 >= 1.5 * ca1 else 0.7 + 0.3 * ca2 / (1.5 * ca1)
    psi_c = 1.0 if cracked else 1.4
    psi_h = max(1.0, math.sqrt(1.5 * ca1 / g.ha))
    v = avc / avco * psi_ed * psi_c * psi_h * vb
    return _aci(
        v,
        0.75 if supplementary else 0.70,
        "17.7.2.1b, 17.7.2.2.1, Table 17.5.3(b)",
        "concrete breakout in shear",
        ca1=ca1,
        AVc=avc,
        AVco=avco,
        psi_ed_V=psi_ed,
        psi_c_V=psi_c,
        psi_h_V=psi_h,
        Vb=vb,
    )


def pryout(g: Group, breakout: Strength) -> Strength:
    kcp = 1.0 if g.hef < 65 else 2.0
    return _aci(
        kcp * breakout.nominal,
        0.70,
        "17.7.3.1b, 17.7.3.1.2, Table 17.5.3(c)",
        "concrete pryout",
        kcp=kcp,
    )


def interaction(tension_ratio: float, shear_ratio: float) -> float | None:
    """17.8: Nua/φNn + Vua/φVn ≤ 1.2 unless either ratio ≤ 0.2 (17.8.2)."""
    if tension_ratio <= 0.2 or shear_ratio <= 0.2:
        return None
    return tension_ratio + shear_ratio
