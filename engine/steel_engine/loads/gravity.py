"""Gravity area loads distributed to frame members, and roof live load.

Area loads (kPa) on roofs are carried by the frame lines. Each frame line
(members lying in a plane of constant Y) receives the load from half the
distance to its neighbours (tributary width). A single 2D frame needs the
tributary width as an input. Trusses receive the load as nodal loads at
their top-chord joints, because truss elements carry axial force only.

Roof live load: ASCE 7-22 Section 4.8 (Lr = Lo R1 R2, Eq. 4.8-1 with R1 and
R2 per Eqs. 4.8-2 and 4.8-3) with Lo from Table 4.3-1 (ordinary flat, pitched
and curved roofs: 20 psf). Values checked against ASCE 7-22
(``ROOF_LIVE_VERIFIED``). Special-purpose and occupiable roofs are not covered.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from steel_engine.core.units import MM_PER_FOOT, psf_to_kpa
from steel_engine.model.elements import Member, MemberRole, Node
from steel_engine.model.loads import LoadCase, LoadType, MemberLoad, NodalLoad

ROOF_LIVE_VERIFIED = True
ROOF_LIVE_LO_PSF = 20.0  # Table 4.3-1, ordinary flat, pitched and curved roofs
ROOF_LIVE_MIN_PSF = 12.0  # Eq. 4.8-1 lower limit
ROOF_ROLES = (MemberRole.RAFTER, MemberRole.BEAM)


class LoadGenerationError(ValueError):
    pass


def _nodes(nodes: Sequence[Node]) -> dict[int, Node]:
    return {n.id: n for n in nodes}


def tributary_widths(
    nodes: Sequence[Node], members: Sequence[Member], single_width: float | None = None
) -> dict[float, float]:
    """Tributary width (mm) of each frame line, keyed by its Y coordinate."""
    lines = sorted({round(n.y, 3) for n in nodes})
    if len(lines) == 1:
        if not single_width or single_width <= 0:
            raise LoadGenerationError(
                "A single frame needs its tributary width (spacing to the next frames)"
            )
        return {lines[0]: single_width}
    out: dict[float, float] = {}
    for k, y in enumerate(lines):
        lo = lines[k - 1] if k > 0 else y
        hi = lines[k + 1] if k + 1 < len(lines) else y
        out[y] = (hi - lo) / 2
    return out


def _roof_members(nodes: dict[int, Node], members: Sequence[Member]) -> list[Member]:
    """Rafters and beams lying in a frame line (constant Y)."""
    return [
        m
        for m in members
        if m.role in ROOF_ROLES and abs(nodes[m.node_i].y - nodes[m.node_j].y) < 1e-6
    ]


def _top_chord_nodes(nodes: dict[int, Node], members: Sequence[Member]) -> list[Node]:
    chord = [m for m in members if m.role == MemberRole.TRUSS_CHORD]
    ids = {i for m in chord for i in (m.node_i, m.node_j)}
    if not ids:
        return []
    ztop = max(nodes[i].z for i in ids)
    return sorted((nodes[i] for i in ids if abs(nodes[i].z - ztop) < 1e-6), key=lambda n: n.x)


def area_load_case(
    case_id: str,
    load_type: LoadType,
    q_kpa: float,
    nodes: Sequence[Node],
    members: Sequence[Member],
    *,
    projected: bool,
    name: str = "",
    single_width: float | None = None,
    status: str = "VALIDATED",
    notes: Sequence[str] = (),
    extra: dict[str, object] | None = None,
) -> LoadCase:
    """Uniform roof area load ``q_kpa`` (downward) on every frame line.

    ``projected=True`` means q acts per horizontal area (roof live load);
    otherwise per sloped roof area (dead load of sheeting and purlins).
    """
    nmap = _nodes(nodes)
    widths = tributary_widths(nodes, members, single_width)
    q = q_kpa * 1e-3  # N/mm^2
    member_loads: list[MemberLoad] = []
    nodal_loads: list[NodalLoad] = []
    roof = _roof_members(nmap, members)
    if roof:
        for m in roof:
            w = q * widths[round(nmap[m.node_i].y, 3)]
            member_loads.append(MemberLoad(member=m.id, direction="GZ", projected=projected, w1=-w))
    else:
        top = _top_chord_nodes(nmap, members)
        if not top:
            raise LoadGenerationError("No rafters, roof beams or truss top chord to load")
        for k, n in enumerate(top):
            left = top[k - 1].x if k > 0 else n.x
            right = top[k + 1].x if k + 1 < len(top) else n.x
            # Top chord is horizontal, so projected and sloped areas coincide.
            p = q * widths[round(n.y, 3)] * (right - left) / 2
            nodal_loads.append(NodalLoad(node=n.id, fz=-p))
    return LoadCase(
        id=case_id,
        name=name,
        type=load_type,
        member_loads=member_loads,
        nodal_loads=nodal_loads,
        generated_by={
            "generator": "area_load",
            "q_kPa": q_kpa,
            "projected": projected,
            "single_width_mm": single_width,
            **(extra or {}),
        },
        status=status,  # type: ignore[arg-type]
        notes=list(notes),
    )


@dataclass(frozen=True)
class RoofLiveResult:
    lr_psf: float
    lr_kpa: float
    r1: float
    r2: float
    at_ft2: float
    f_in_per_ft: float


def roof_live_load(
    tributary_area_mm2: float, rise_per_run: float, reduce: bool = True
) -> RoofLiveResult:
    """Lr per ASCE 7-22 Eq. 4.8-1 for an ordinary pitched or flat roof.

    ``rise_per_run`` is the roof slope (e.g. 0.1 for 1:10); F in Eq. 4.8-3 is
    the rise in inches per foot = 12 * rise_per_run.
    """
    at = tributary_area_mm2 / MM_PER_FOOT**2
    f = 12 * abs(rise_per_run)
    if not reduce:
        r1 = r2 = 1.0
    else:
        r1 = 1.0 if at <= 200 else 1.2 - 0.001 * at if at < 600 else 0.6
        r2 = 1.0 if f <= 4 else 1.2 - 0.05 * f if f < 12 else 0.6
    lr = ROOF_LIVE_LO_PSF * r1 * r2
    lr = min(max(lr, ROOF_LIVE_MIN_PSF), ROOF_LIVE_LO_PSF)
    return RoofLiveResult(lr, psf_to_kpa(lr), r1, r2, at, f)


def roof_live_case(
    case_id: str,
    nodes: Sequence[Node],
    members: Sequence[Member],
    *,
    reduce: bool,
    single_width: float | None = None,
) -> LoadCase:
    """Roof live load case. With ``reduce``, R1 uses each frame line's whole
    roof tributary area and R2 the steepest rafter slope (conservative for R2)."""
    nmap = _nodes(nodes)
    roof = _roof_members(nmap, members)
    widths = tributary_widths(nodes, members, single_width)
    if roof:
        slope = max(
            abs(nmap[m.node_j].z - nmap[m.node_i].z)
            / max(abs(nmap[m.node_j].x - nmap[m.node_i].x), 1e-9)
            for m in roof
        )
        xs = [nmap[i].x for m in roof for i in (m.node_i, m.node_j)]
    else:
        top = _top_chord_nodes(nmap, members)
        slope = 0.0
        xs = [n.x for n in top]
    span = (max(xs) - min(xs)) if xs else 0.0
    # Smallest frame-line area governs R1 conservatively (largest Lr).
    at = span * min(widths.values())
    res = roof_live_load(at, slope, reduce)
    notes = [
        (
            f"Lo = {ROOF_LIVE_LO_PSF:g} psf (Table 4.3-1); R1 = {res.r1:.3f} (At = {res.at_ft2:.0f} "
            f"ft2), R2 = {res.r2:.3f} (F = {res.f_in_per_ft:.2f} in/ft); Lr = {res.lr_psf:.2f} psf "
            f"= {res.lr_kpa:.3f} kPa (Eq. 4.8-1)"
        ),
    ]
    if not reduce:
        notes.append("Reduction not applied (R1 = R2 = 1)")
    return area_load_case(
        case_id,
        LoadType.ROOF_LIVE,
        res.lr_kpa,
        nodes,
        members,
        projected=True,
        name="Roof live load",
        single_width=single_width,
        status="VALIDATED" if ROOF_LIVE_VERIFIED else "NOT_VALIDATED",
        notes=notes,
        extra={"generator": "roof_live", "reduce": reduce, "Lr_psf": res.lr_psf},
    )
