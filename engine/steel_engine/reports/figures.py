"""Report figures as vector drawings (paper millimetres, drawn by the same
code as the drawing sheets): the model geometry, and the force diagrams and
deflected shape of one frame plane under one result set."""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from steel_engine.analysis.run import AnalysisResults, MemberStations, ResultSet
from steel_engine.drawings.context import TOL, Context
from steel_engine.drawings.core import Polyline, Sheet
from steel_engine.model.elements import Member, MemberRole
from steel_engine.reports.units import Kind, Units

FIG_W = 170.0  # mm, the A4 text width
FIG_H = 95.0

ROLE_LAYER = {
    MemberRole.COLUMN: "S-MEMBER",
    MemberRole.RAFTER: "S-MEMBER",
    MemberRole.BEAM: "S-MEMBER",
    MemberRole.TRUSS_CHORD: "S-MEMBER",
    MemberRole.TRUSS_WEB: "S-SECONDARY",
    MemberRole.BRACE: "S-BRACING",
    MemberRole.EAVE_STRUT: "S-SECONDARY",
    MemberRole.STRUT: "S-SECONDARY",
    MemberRole.OTHER: "S-SECONDARY",
}

Proj = Callable[[float, float, float], tuple[float, float]]

# component index in ResultSet forces rows, label, unit kind
COMPONENTS: dict[str, tuple[int, str, Kind]] = {
    "N": (0, "Axial force N (+ tension)", "force"),
    "Vz": (2, "Major-axis shear Vz", "force"),
    "My": (4, "Major-axis moment My (drawn on the tension side)", "moment"),
    "T": (3, "Torsion T", "moment"),
}


@dataclass(frozen=True)
class _Fit:
    s: float  # model mm per paper mm
    ox: float
    oy: float

    def p(self, u: float, v: float) -> tuple[float, float]:
        return self.ox + u / self.s, self.oy + v / self.s


def _fit(pts: list[tuple[float, float]], w: float, h: float, margin: float) -> _Fit:
    us = [p[0] for p in pts] or [0.0]
    vs = [p[1] for p in pts] or [0.0]
    du, dv = max(max(us) - min(us), 1.0), max(max(vs) - min(vs), 1.0)
    s = max(du / (w - 2 * margin), dv / (h - 2 * margin))
    ox = w / 2 - (min(us) + du / 2) / s
    oy = h / 2 - (min(vs) + dv / 2) / s
    return _Fit(s, ox, oy)


def _iso(x: float, y: float, z: float) -> tuple[float, float]:
    c, s = math.cos(math.radians(30)), math.sin(math.radians(30))
    return (x - y) * c, z + (x + y) * s


def _xz(x: float, y: float, z: float) -> tuple[float, float]:
    return x, z


def _support(sheet: Sheet, x: float, y: float, fixed: bool) -> None:
    a = 1.6
    sheet.add(Polyline(((x, y), (x - a, y - 2 * a), (x + a, y - 2 * a)), "S-SUPPORT", True, fixed))


def geometry_figure(ctx: Context, labels: bool = True) -> Sheet:
    """The whole model: isometric for a 3D model, elevation for a plane frame."""
    sheet = Sheet("FIG", "Geometry", FIG_W, FIG_H)
    proj: Proj = _iso if ctx.doc.model.plane == "3D" else _xz
    nodes = ctx.nodes
    pts = [proj(n.x, n.y, n.z) for n in nodes.values()]
    f = _fit(pts, FIG_W, FIG_H, 8.0)
    for m in ctx.members:
        a, b = ctx.ends(m)
        p1, p2 = f.p(*proj(a.x, a.y, a.z)), f.p(*proj(b.x, b.y, b.z))
        sheet.line(*p1, *p2, ROLE_LAYER.get(m.role, "S-SECONDARY"))
    for s in ctx.doc.model.supports:
        n = nodes.get(s.node)
        if n is not None:
            _support(sheet, *f.p(*proj(n.x, n.y, n.z)), s.rx or s.ry or s.rz)
    if labels and proj is _xz and len(ctx.members) <= 60:
        for m in ctx.members:
            a, b = ctx.ends(m)
            u, v = f.p((a.x + b.x) / 2, (a.z + b.z) / 2)
            sheet.text(u + 0.8, v + 0.8, f"{m.id} ({ctx.marks.get(m.id, '')})", 1.6, "S-MARK")
        for n in nodes.values():
            u, v = f.p(n.x, n.z)
            sheet.text(u - 0.8, v + 0.8, str(n.id), 1.4, "S-GRID-TEXT", "end")
    _axes(sheet, proj is _iso)
    return sheet


def _axes(sheet: Sheet, iso: bool) -> None:
    x0, y0, L = 6.0, 6.0, 7.0
    dirs = (
        [("X", _iso(1, 0, 0)), ("Y", _iso(0, 1, 0)), ("Z", _iso(0, 0, 1))]
        if iso
        else [("X", (1.0, 0.0)), ("Z", (0.0, 1.0))]
    )
    for name, (du, dv) in dirs:
        n = math.hypot(du, dv)
        x1, y1 = x0 + L * du / n, y0 + L * dv / n
        sheet.line(x0, y0, x1, y1, "S-ANNO")
        sheet.text(x1 + 0.6 * du / n, y1 + 0.6 * dv / n, name, 1.6, "S-ANNO", "middle")


# ------------------------------------------------------------------ frame plane


def plane_members(ctx: Context, y: float) -> list[Member]:
    out = []
    for m in ctx.members:
        a, b = ctx.ends(m)
        if abs(a.y - y) <= TOL and abs(b.y - y) <= TOL and (abs(a.x - b.x) > TOL or a.z != b.z):
            out.append(m)
    return out


def governing_plane(ctx: Context, rs: ResultSet) -> float:
    """The frame plane (global Y) of the member with the largest |My|."""
    if ctx.doc.model.plane != "3D":
        return next(iter(ctx.nodes.values())).y if ctx.nodes else 0.0
    best, y = -1.0, 0.0
    for r in rs.members:
        m = next((mm for mm in ctx.members if mm.id == r.member), None)
        if m is None:
            continue
        a, b = ctx.ends(m)
        if abs(a.y - b.y) > TOL:
            continue
        v = max((abs(row[4]) for row in r.forces), default=0.0)
        if v > best:
            best, y = v, a.y
    return y


def max_component(rs: ResultSet, idx: int, ids: set[int] | None = None) -> float:
    return max(
        (abs(row[idx]) for r in rs.members if ids is None or r.member in ids for row in r.forces),
        default=0.0,
    )


def diagram_figure(
    ctx: Context,
    res: AnalysisResults,
    rs: ResultSet,
    members: list[Member],
    comp: str,
    units: Units,
) -> Sheet:
    idx, _, kind = COMPONENTS[comp]
    sheet = Sheet("FIG", comp, FIG_W, FIG_H)
    st = {s.member: s for s in res.members}
    forces = {r.member: r.forces for r in rs.members}
    pts = [(n.x, n.z) for m in members for n in ctx.ends(m)]
    f = _fit(pts, FIG_W, FIG_H, 16.0)
    ids = {m.id for m in members}
    vmax = max_component(rs, idx, ids)
    scale = 11.0 / vmax if vmax > 0 else 0.0  # paper mm per unit
    sign = -1.0 if comp == "My" else 1.0  # +My puts local +z in compression
    for m in members:
        a, _b = ctx.ends(m)
        s = st.get(m.id)
        rows = forces.get(m.id)
        if s is None or rows is None:
            continue
        ex, ez = np.array(s.local_axes[0]), np.array(s.local_axes[2])
        nz = np.array([ez[0], ez[2]])
        if np.linalg.norm(nz) < 1e-9:  # local z out of the plane: use local y
            ey = np.array(s.local_axes[1])
            nz = np.array([ey[0], ey[2]])
        nz = nz / (np.linalg.norm(nz) or 1.0)
        base = []
        curve = []
        for x, row in zip(s.stations, rows, strict=True):
            px, pz = a.x + ex[0] * x, a.z + ex[2] * x
            bu, bv = f.p(px, pz)
            off = sign * row[idx] * scale
            base.append((bu, bv))
            curve.append((bu + nz[0] * off, bv + nz[1] * off))
        sheet.line(*base[0], *base[-1], "S-MEMBER")
        if scale:
            sheet.add(Polyline((base[0], *curve, base[-1]), "S-SECONDARY"))
            k = int(np.argmax([abs(r[idx]) for r in rows]))
            val = rows[k][idx]
            if vmax and abs(val) >= 0.04 * vmax:
                u, v = curve[k]
                if k in (0, len(rows) - 1):  # keep labels at joints apart: move inward
                    du, dv = base[-1][0] - base[0][0], base[-1][1] - base[0][1]
                    dl = math.hypot(du, dv) or 1.0
                    step = 3.0 if k == 0 else -3.0
                    u, v = u + step * du / dl, v + step * dv / dl
                sheet.text(u + 0.6, v + 0.6, units.fmt(kind, val, 3), 1.5, "S-MARK")
    for sp in ctx.doc.model.supports:
        n = ctx.nodes.get(sp.node)
        if n is not None and any(n.id in (m.node_i, m.node_j) for m in members):
            _support(sheet, *f.p(n.x, n.z), sp.rx or sp.ry or sp.rz)
    sheet.text(FIG_W - 2, 3, f"Values in {units.unit(kind)}", 1.6, "S-ANNO", "end")
    return sheet


def deflected_figure(
    ctx: Context,
    res: AnalysisResults,
    rs: ResultSet,
    members: list[Member],
    units: Units,
) -> tuple[Sheet, float]:
    """Deflected shape (amplified) over the undeformed members (dashed).
    Returns the sheet and the amplification factor."""
    sheet = Sheet("FIG", "Deflected shape", FIG_W, FIG_H)
    st = {s.member: s for s in res.members}
    defl = {r.member: r.deflection for r in rs.members}
    pts = [(n.x, n.z) for m in members for n in ctx.ends(m)]
    f = _fit(pts, FIG_W, FIG_H, 14.0)
    dmax = 0.0
    for m in members:
        for d in defl.get(m.id, []):
            dmax = max(dmax, math.hypot(*_global(st[m.id], d)[::2]))
    amp = 9.0 * f.s / dmax if dmax > 0 else 0.0
    for m in members:
        a, b = ctx.ends(m)
        s = st.get(m.id)
        rows = defl.get(m.id)
        p1, p2 = f.p(a.x, a.z), f.p(b.x, b.z)
        sheet.line(*p1, *p2, "S-HIDDEN")
        if s is None or rows is None:
            continue
        ex = np.array(s.local_axes[0])
        curve = []
        for x, d in zip(s.stations, rows, strict=True):
            g = _global(s, d)
            curve.append(f.p(a.x + ex[0] * x + amp * g[0], a.z + ex[2] * x + amp * g[2]))
        sheet.add(Polyline(tuple(curve), "S-MEMBER"))
    for sp in ctx.doc.model.supports:
        n = ctx.nodes.get(sp.node)
        if n is not None and any(n.id in (m.node_i, m.node_j) for m in members):
            _support(sheet, *f.p(n.x, n.z), sp.rx or sp.ry or sp.rz)
    sheet.text(
        FIG_W - 2, 3, f"Displacements amplified ×{amp:.0f}" if amp else "No displacement",
        1.6, "S-ANNO", "end",
    )  # fmt: skip
    return sheet, amp


def _global(s: MemberStations, d: list[float]) -> np.ndarray:
    r = np.array(s.local_axes)  # rows: local x, y, z in global
    return np.asarray(r.T @ np.array(d[:3]))
