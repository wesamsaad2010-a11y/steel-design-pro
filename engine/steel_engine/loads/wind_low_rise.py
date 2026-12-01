"""MWFRS wind loads on low-rise buildings, ASCE 7-22 Chapter 28 (Envelope
Procedure), applied to transverse frames.

p = qh Kd [(GCpf) - (GCpi)] (Eq. 28.3-1) with qh from Eq. 26.10-1 at the mean
roof height h (eave height for roof angles up to 10 degrees), Kh from Table
26.10-1 including the Chapter 28 Exposure B footnote, (GCpf) from Figure
28.3-1 and (GCpi) from Table 26.13-1, each sign of (GCpi) separately.

How the figure is applied to frames lying in planes of constant Y (X =
building width across the frames, Y = building length):

* Load Case 1 (wind across the ridge, +X or -X): walls are zones 1 (windward)
  and 4 (leeward), roof slopes zones 2 (windward) and 3 (leeward). The end
  zones 1E-4E occupy a strip 2a wide at the end wall nearest the windward
  corner; each end is taken as that corner in turn.
* Load Case 2 (wind along the ridge, +Y or -Y): the side wall and roof slope
  on the side of the windward corner are zones 1 and 2, the other side zones
  3 (roof) and 4 (wall); zones 1E-4E occupy the strip 2a wide at the
  windward end wall. Each side is taken as the windward corner in turn. The
  end-wall zones 5, 5E, 6 and 6E act on the end walls and load the
  longitudinal bracing, not the frames, so they are not applied here.
* Section 28.3.2.1: a negative (GCpf) of zone 2 / 2E applies only for a
  distance from the windward roof edge of min(0.5 x building dimension
  parallel to the wind, 2.5 he); further on, the zone 3 / 3E value is used.
  For Load Case 2 the distance is measured along the ridge from the windward
  end wall (interpretation stated in the case notes).
* Each frame line receives the pressure on its tributary strip (half the
  distance to the neighbouring frame lines). Where a strip crosses a zone
  boundary, the pressures of the parts are added, so the resultant on each
  frame is exact for the tributary model.
* Pressures act normal to the surface: positive toward it. Member loads are
  per unit member length in global X and Z.

Scope limits, all refused with a message rather than approximated:
open buildings (Chapters 27/30 canopies), mean roof height above 60 ft or
above the least horizontal dimension (not low-rise, Section 26.2), monoslope
or multi-ridge roofs (not covered by Figure 28.3-1), truss roofs. Torsional
load cases (Figure 28.3-2), parapets (28.3.4) and overhangs (28.3.5) are not
generated; the notes say so. The minimum load of Section 28.3.6 is a separate
generator (``minimum_wind_cases``).

Status NOT_VALIDATED: the coefficients were checked against Figure 28.3-1,
but the zone layout on frames awaits a benchmark comparison with a published
worked example (``LOW_RISE_VERIFIED``).
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Literal

from steel_engine.core.units import MM_PER_FOOT, psf_to_kpa
from steel_engine.loads.gravity import tributary_widths
from steel_engine.loads.wind import (
    GCPI,
    KD_BUILDINGS,
    Enclosure,
    Exposure,
    WindInputError,
    velocity_pressure,
)
from steel_engine.model.elements import Member, MemberRole, Node
from steel_engine.model.loads import LoadCase, LoadType, MemberLoad

LOW_RISE_VERIFIED = False

# Figure 28.3-1, Load Case 1: roof angle (deg) -> zones 1, 2, 3, 4, 1E, 2E, 3E, 4E.
# Rows 0-5 and 30-45 are constant over their range; note 2 permits linear
# interpolation for other angles.
CASE1_ROWS: tuple[tuple[float, tuple[float, ...]], ...] = (
    (0.0, (0.40, -0.69, -0.37, -0.29, 0.61, -1.07, -0.53, -0.43)),
    (5.0, (0.40, -0.69, -0.37, -0.29, 0.61, -1.07, -0.53, -0.43)),
    (20.0, (0.53, -0.69, -0.48, -0.43, 0.80, -1.07, -0.69, -0.64)),
    (30.0, (0.56, 0.21, -0.43, -0.37, 0.69, 0.27, -0.53, -0.48)),
    (45.0, (0.56, 0.21, -0.43, -0.37, 0.69, 0.27, -0.53, -0.48)),
    (90.0, (0.56, 0.56, -0.37, -0.37, 0.69, 0.69, -0.48, -0.48)),
)
ZONES1 = ("1", "2", "3", "4", "1E", "2E", "3E", "4E")
# Figure 28.3-1, Load Case 2 (all roof angles 0-90).
CASE2: dict[str, float] = {
    "1": -0.45,
    "2": -0.69,
    "3": -0.37,
    "4": -0.45,
    "5": 0.40,
    "6": -0.29,
    "1E": -0.48,
    "2E": -1.07,
    "3E": -0.53,
    "4E": -0.48,
    "5E": 0.61,
    "6E": -0.43,
}
LOW_RISE_MAX_H_FT = 60.0  # Section 26.2 definition of a low-rise building
MIN_WALL_PSF = 16.0  # Section 28.3.6
MIN_ROOF_PSF = 8.0  # Section 28.3.6, roof area projected on a vertical plane

_TOL = 1.0  # mm


def gcpf_case1(theta_deg: float) -> dict[str, float]:
    """(GCpf) of Load Case 1 at roof angle theta, interpolated per note 2."""
    if not 0.0 <= theta_deg <= 90.0:
        raise WindInputError("Roof angle must be between 0 and 90 degrees")
    for (t0, v0), (t1, v1) in itertools.pairwise(CASE1_ROWS):
        if theta_deg <= t1:
            f = 0.0 if t1 == t0 else (theta_deg - t0) / (t1 - t0)
            return {z: a + (b - a) * f for z, a, b in zip(ZONES1, v0, v1, strict=True)}
    raise AssertionError("unreachable")


def dimension_a(least_mm: float, h_mm: float, theta_deg: float) -> float:
    """Edge strip width a of Figure 28.3-1 (mm)."""
    a = min(0.1 * least_mm, 0.4 * h_mm)
    a = max(a, 0.04 * least_mm, 3.0 * MM_PER_FOOT)
    if theta_deg <= 7.0 and least_mm > 300.0 * MM_PER_FOOT:
        a = min(a, 0.8 * h_mm)
    return a


@dataclass(frozen=True)
class FrameGeometry:
    x_min: float
    x_max: float
    base_z: float
    eave_z: float
    ridge_z: float
    ridge_x: float
    theta_deg: float
    roof: list[Member]
    walls: list[tuple[Member, int]]  # perimeter column, -1 (wall at x_min) or +1 (x_max)

    @property
    def width(self) -> float:
        return self.x_max - self.x_min

    @property
    def eave_height(self) -> float:
        return self.eave_z - self.base_z

    @property
    def mean_roof_height(self) -> float:
        """h of Figure 28.3-1: eave height for theta <= 10 degrees."""
        if self.theta_deg <= 10.0:
            return self.eave_height
        return (self.eave_z + self.ridge_z) / 2 - self.base_z


def frame_geometry(nodes: dict[int, Node], members: Sequence[Member]) -> FrameGeometry:
    """Roof shape of the transverse frames (from all frame lines together)."""
    in_plane = [m for m in members if abs(nodes[m.node_i].y - nodes[m.node_j].y) < 1e-6]
    roof = [m for m in in_plane if m.role in (MemberRole.RAFTER, MemberRole.BEAM)]
    if not roof:
        if any(m.role == MemberRole.TRUSS_CHORD for m in members):
            raise WindInputError("Wind loads on truss roofs are not implemented yet")
        raise WindInputError("No rafters or roof beams in the frames to load")
    xs = [n.x for n in nodes.values()]
    x_min, x_max = min(xs), max(xs)
    base_z = min(n.z for n in nodes.values())
    rnodes = [nodes[i] for m in roof for i in (m.node_i, m.node_j)]
    ridge_z = max(n.z for n in rnodes)
    eave_z = min(n.z for n in rnodes)
    theta = 0.0
    for m in roof:
        a, b = nodes[m.node_i], nodes[m.node_j]
        dx = abs(b.x - a.x)
        if dx < _TOL:
            raise WindInputError(f"Roof member {m.id} is vertical")
        theta = max(theta, math.degrees(math.atan(abs(b.z - a.z) / dx)))
    if ridge_z - eave_z < _TOL:
        ridge_x = (x_min + x_max) / 2  # flat roof: zone 2/3 boundary at mid-width
    else:
        tops = [n.x for n in rnodes if abs(n.z - ridge_z) < _TOL]
        ridge_x = (min(tops) + max(tops)) / 2
        if ridge_x - x_min < _TOL or x_max - ridge_x < _TOL:
            raise WindInputError(
                "Monoslope roofs are not covered by Figure 28.3-1 (gable or flat roofs only)"
            )
        for m in roof:
            a, b = sorted((nodes[m.node_i], nodes[m.node_j]), key=lambda n: n.x)
            mid = (a.x + b.x) / 2
            rising = b.z - a.z
            if (mid < ridge_x and rising < -_TOL) or (mid > ridge_x and rising > _TOL):
                raise WindInputError(
                    "Only gable roofs with a single ridge are covered by Figure 28.3-1"
                )
    walls: list[tuple[Member, int]] = []
    for m in in_plane:
        if m.role != MemberRole.COLUMN:
            continue
        a, b = nodes[m.node_i], nodes[m.node_j]
        if abs(a.x - b.x) > _TOL:
            continue
        if abs(a.x - x_min) < _TOL:
            walls.append((m, -1))
        elif abs(a.x - x_max) < _TOL:
            walls.append((m, 1))
    if not walls:
        raise WindInputError("No perimeter columns found to carry the wall pressures")
    return FrameGeometry(x_min, x_max, base_z, eave_z, ridge_z, ridge_x, theta, roof, walls)


@dataclass(frozen=True)
class WindLowRiseInput:
    v_mps: float
    exposure: Exposure
    enclosure: Enclosure
    kzt: float = 1.0
    ground_elevation_m: float | None = None
    # Single frame only: tributary width, building length and whether the
    # frame is an end frame (its strip starts at the end wall).
    single_width: float | None = None
    building_length: float | None = None
    end_frame: bool = False
    case_prefix: str = "W"
    extra: dict[str, object] = field(default_factory=dict)


def _strips(
    nodes: Sequence[Node], members: Sequence[Member], inp: WindLowRiseInput
) -> tuple[float, dict[float, tuple[float, float]]]:
    """Building length and each frame line's strip [y0, y1] measured from the
    end at minimum Y."""
    lines = sorted({round(n.y, 3) for n in nodes})
    if len(lines) == 1:
        w = inp.single_width
        length = inp.building_length
        if not w or w <= 0 or not length or length <= 0:
            raise WindInputError("A single frame needs its tributary width and the building length")
        if w > length:
            raise WindInputError("The tributary width exceeds the building length")
        if inp.end_frame:
            return length, {lines[0]: (0.0, w)}
        return length, {lines[0]: (length / 2 - w / 2, length / 2 + w / 2)}
    widths = tributary_widths(nodes, members)
    y0 = lines[0]
    out: dict[float, tuple[float, float]] = {}
    for k, y in enumerate(lines):
        lo = y0 if k == 0 else (lines[k - 1] + y) / 2
        out[y] = (lo - y0, lo - y0 + widths[y])
    return lines[-1] - y0, out


def _segments(lo: float, hi: float, cuts: Sequence[float]) -> list[tuple[float, float]]:
    pts = sorted({lo, hi, *(c for c in cuts if lo < c < hi)})
    return list(itertools.pairwise(pts))


@dataclass(frozen=True)
class _Case:
    load_case: int  # 1 or 2
    direction: str  # +X, -X, +Y or -Y
    corner: str  # description of the windward corner
    gcpi: float


def low_rise_wind_cases(
    nodes: Sequence[Node], members: Sequence[Member], inp: WindLowRiseInput
) -> list[LoadCase]:
    """All basic load cases of Figure 28.3-1 for the frames, each with +GCpi
    and -GCpi."""
    if inp.enclosure == "open":
        raise WindInputError(
            "Chapter 28 does not cover open buildings; open-building (canopy) wind loads "
            "are not implemented yet"
        )
    nmap = {n.id: n for n in nodes}
    geo = frame_geometry(nmap, members)
    length, strips = _strips(nodes, members, inp)
    h = geo.mean_roof_height
    least = min(geo.width, length)
    if h <= 0:
        raise WindInputError("Mean roof height must be positive")
    if h > LOW_RISE_MAX_H_FT * MM_PER_FOOT or h > least:
        raise WindInputError(
            "Not a low-rise building (Section 26.2: h <= 60 ft and h <= least horizontal "
            "dimension); the Chapter 27 directional procedure is not implemented yet"
        )
    q = velocity_pressure(
        h, inp.v_mps, inp.exposure, inp.kzt, inp.ground_elevation_m, chapter28=True
    )
    qkd = q.q_kpa * KD_BUILDINGS * 1e-3  # N/mm^2
    a = dimension_a(least, h, geo.theta_deg)
    he = geo.eave_height
    gc1 = gcpf_case1(geo.theta_deg)
    gcpi_mag = GCPI[inp.enclosure]

    cases: list[_Case] = []
    for gcpi in (gcpi_mag, -gcpi_mag):
        for d in ("+X", "-X"):
            for corner in ("Y min", "Y max"):
                cases.append(_Case(1, d, f"windward corner at {corner} end", gcpi))
        for d in ("+Y", "-Y"):
            for corner in ("X min", "X max"):
                cases.append(_Case(2, d, f"windward corner on {corner} side", gcpi))

    out: list[LoadCase] = []
    for k, c in enumerate(cases, start=1):
        loads = _case_loads(c, geo, nmap, strips, length, a, he, gc1, qkd)
        out.append(
            LoadCase(
                id=f"{inp.case_prefix}{k}",
                name=(
                    f"Wind LC{c.load_case} {c.direction}, {c.corner}, "
                    f"GCpi {'+' if c.gcpi >= 0 else '-'}{abs(c.gcpi):g}"
                ),
                type=LoadType.WIND,
                member_loads=loads,
                generated_by={
                    "generator": "wind_low_rise",
                    "load_case": c.load_case,
                    "direction": c.direction,
                    "corner": c.corner,
                    "GCpi": c.gcpi,
                    "v_mps": inp.v_mps,
                    "V_mph": q.v_mph,
                    "exposure": inp.exposure,
                    "enclosure": inp.enclosure,
                    "Kzt": inp.kzt,
                    "Ke": q.ke,
                    "Kh": q.kz,
                    "Kd": KD_BUILDINGS,
                    "h_mm": h,
                    "he_mm": he,
                    "theta_deg": geo.theta_deg,
                    "a_mm": a,
                    "qh_kPa": q.q_kpa,
                    **inp.extra,
                },
                status="VALIDATED" if LOW_RISE_VERIFIED else "NOT_VALIDATED",
                notes=_notes(c, q.q_kpa, q.kz, h, he, geo.theta_deg, a, length, geo.width),
            )
        )
    return out


def _notes(
    c: _Case,
    qh: float,
    kh: float,
    h: float,
    he: float,
    theta: float,
    a: float,
    length: float,
    width: float,
) -> list[str]:
    notes = [
        (
            f"qh = {qh:.3f} kPa at h = {h / 1000:.2f} m (Eq. 26.10-1, Kh = {kh:.3f}); "
            f"p = qh Kd [(GCpf) - (GCpi)] (Eq. 28.3-1), Kd = {KD_BUILDINGS:g}"
        ),
        f"Roof angle {theta:.1f} deg; a = {a / 1000:.2f} m (Figure 28.3-1)",
    ]
    dim = width if c.load_case == 1 else length
    notes.append(
        f"Negative zone 2/2E applied for {min(0.5 * dim, 2.5 * he) / 1000:.2f} m from the "
        "windward edge, zone 3/3E beyond (Section 28.3.2.1)"
        + ("; measured along the ridge from the windward end wall" if c.load_case == 2 else "")
    )
    if c.load_case == 2:
        notes.append(
            "End-wall zones 5, 5E, 6, 6E load the longitudinal bracing and are not applied to "
            "the frames"
        )
    notes.append(
        "Torsional load cases (Figure 28.3-2) are not generated: required unless an "
        "exception of Section 28.3.2 applies"
    )
    return notes


def _normal_out(a: Node, b: Node) -> tuple[float, float]:
    """Outward (upward) unit normal of a roof member in the XZ plane."""
    dx, dz = b.x - a.x, b.z - a.z
    n = math.hypot(dx, dz)
    nx, nz = -dz / n, dx / n
    return (nx, nz) if nz > 0 else (-nx, -nz)


def _case_loads(
    c: _Case,
    geo: FrameGeometry,
    nodes: dict[int, Node],
    strips: dict[float, tuple[float, float]],
    length: float,
    a: float,
    he: float,
    gc1: dict[str, float],
    qkd: float,
) -> list[MemberLoad]:
    loads: list[MemberLoad] = []
    # Distance along Y from the end wall carrying the E zones.
    if c.load_case == 1:
        e_end_min = c.corner.endswith("Y min end")
        windward_x_min = c.direction == "+X"
        d23 = min(0.5 * geo.width, 2.5 * he)
    else:
        e_end_min = c.direction == "+Y"
        corner_x_min = c.corner.endswith("X min side")
        d23 = min(0.5 * length, 2.5 * he)

    def t_range(y: float) -> tuple[float, float]:
        y0, y1 = strips[y]
        return (y0, y1) if e_end_min else (length - y1, length - y0)

    def coef(zone: str, t: float, u: float | None) -> float:
        """(GCpf) of base zone 1-4 at distance t from the E end along Y and u
        from the windward roof edge along X (Load Case 1 roof only)."""
        end = t < 2 * a
        if c.load_case == 1:
            if zone == "2":
                z2 = gc1["2E" if end else "2"]
                if z2 < 0 and u is not None and u > d23:
                    return gc1["3E" if end else "3"]
                return z2
            return gc1[zone + ("E" if end else "")]
        if zone == "2":
            z2 = CASE2["2E" if end else "2"]
            if z2 < 0 and t > d23:
                return CASE2["3E" if end else "3"]
            return z2
        return CASE2[zone + ("E" if end else "")]

    def integrate(zone: str, y: float, u: float | None) -> float:
        """Sum of (GCpf - GCpi) x strip width over the frame's strip (mm)."""
        t0, t1 = t_range(y)
        cuts = [2 * a] + ([d23] if c.load_case == 2 else [])
        total = 0.0
        for s0, s1 in _segments(t0, t1, cuts):
            total += (coef(zone, (s0 + s1) / 2, u) - c.gcpi) * (s1 - s0)
        return total

    for col, side in sorted(geo.walls, key=lambda w: w[0].id):
        y = round(nodes[col.node_i].y, 3)
        if c.load_case == 1:
            windward = (side < 0) == windward_x_min
            zone = "1" if windward else "4"
        else:
            zone = "1" if (side < 0) == corner_x_min else "4"
        s = integrate(zone, y, None)
        # Force per unit length = -p n_out; wall outward normal is (side, 0, 0).
        w = -qkd * s * side
        if abs(w) > 0:
            loads.append(MemberLoad(member=col.id, direction="GX", w1=w))
    for m in sorted(geo.roof, key=lambda x: x.id):
        a_n, b_n = nodes[m.node_i], nodes[m.node_j]
        y = round(a_n.y, 3)
        midx = (a_n.x + b_n.x) / 2
        on_min_side = midx < geo.ridge_x
        nx, nz = _normal_out(a_n, b_n)
        if c.load_case == 1:
            windward = on_min_side == windward_x_min
            zone = "2" if windward else "3"
            edge = geo.x_min if windward_x_min else geo.x_max
            ui, uj = abs(a_n.x - edge), abs(b_n.x - edge)
            parts: list[tuple[float, float, float | None]] = []
            if windward and ui != uj and min(ui, uj) < d23 < max(ui, uj):
                f = (d23 - ui) / (uj - ui)
                parts = [(0.0, f, (ui + d23) / 2), (f, 1.0, (d23 + uj) / 2)]
            else:
                parts = [(0.0, 1.0, (ui + uj) / 2)]
        else:
            zone = "2" if on_min_side == corner_x_min else "3"
            parts = [(0.0, 1.0, None)]
        for x1, x2, u in parts:
            s = integrate(zone, y, u)
            fx, fz = -qkd * s * nx, -qkd * s * nz
            comps: tuple[tuple[Literal["GX", "GZ"], float], ...] = (("GX", fx), ("GZ", fz))
            for direction, w in comps:
                if abs(w) > 1e-12:
                    loads.append(MemberLoad(member=m.id, direction=direction, w1=w, x1=x1, x2=x2))
    return loads


def minimum_wind_cases(
    nodes: Sequence[Node], members: Sequence[Member], inp: WindLowRiseInput
) -> list[LoadCase]:
    """Section 28.3.6 minimum MWFRS load for enclosed and partially enclosed
    buildings: 16 psf on the wall area and 8 psf on the roof area projected on
    a vertical plane normal to the wind, as horizontal loads on the windward
    columns and roof slope, in +X and -X."""
    if inp.enclosure not in ("enclosed", "partially_enclosed"):
        return []
    nmap = {n.id: n for n in nodes}
    geo = frame_geometry(nmap, members)
    _, strips = _strips(nodes, members, inp)
    pw = psf_to_kpa(MIN_WALL_PSF) * 1e-3
    pr = psf_to_kpa(MIN_ROOF_PSF) * 1e-3
    out: list[LoadCase] = []
    for sign, label in ((1.0, "+X"), (-1.0, "-X")):
        windward_side = -1 if sign > 0 else 1
        loads: list[MemberLoad] = []
        for col, side in sorted(geo.walls, key=lambda w: w[0].id):
            if side != windward_side:
                continue
            y0, y1 = strips[round(nmap[col.node_i].y, 3)]
            loads.append(MemberLoad(member=col.id, direction="GX", w1=sign * pw * (y1 - y0)))
        for m in sorted(geo.roof, key=lambda x: x.id):
            a_n, b_n = nmap[m.node_i], nmap[m.node_j]
            on_min_side = (a_n.x + b_n.x) / 2 < geo.ridge_x
            if on_min_side != (windward_side < 0) or abs(b_n.z - a_n.z) < _TOL:
                continue
            y0, y1 = strips[round(a_n.y, 3)]
            loads.append(
                MemberLoad(member=m.id, direction="GX", projected=True, w1=sign * pr * (y1 - y0))
            )
        out.append(
            LoadCase(
                id=f"{inp.case_prefix}min{label}",
                name=f"Wind minimum load {label} (Section 28.3.6)",
                type=LoadType.WIND,
                member_loads=loads,
                generated_by={"generator": "wind_minimum", "direction": label, **inp.extra},
                status="VALIDATED" if LOW_RISE_VERIFIED else "NOT_VALIDATED",
                notes=[
                    (
                        f"{MIN_WALL_PSF:g} psf ({psf_to_kpa(MIN_WALL_PSF):.2f} kPa) on the wall and "
                        f"{MIN_ROOF_PSF:g} psf ({psf_to_kpa(MIN_ROOF_PSF):.2f} kPa) on the roof "
                        "projected on a vertical plane (Section 28.3.6), applied on the windward side"
                    ),
                ],
            )
        )
    return out
