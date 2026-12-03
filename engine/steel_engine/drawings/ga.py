"""General-arrangement drawings derived from the analytical model.

Plans and elevations show member centre lines; lengths are node-to-node.
Nothing here is a fabrication dimension.

Plan orientation: model Y (building length) runs left to right on the sheet,
model X (width) runs bottom to top. Lettered grids are the column lines across
the width (X), numbered grids the frame lines along the length (Y).
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Callable

from steel_engine.drawings.context import TOL, Context, grid_letter, saved
from steel_engine.drawings.core import Polyline, Sheet, ViewFrame, fit_view, fmt_length
from steel_engine.drawings.sheet import dim, drawing_area, frame, grid_bubble, view_title
from steel_engine.model.elements import ColdFormedSection, Member, MemberRole

COMMON_NOTES = [
    (
        "Geometry from the analytical model: lines are member centre lines and "
        "lengths are node to node. They are not cut lengths."
    ),
    (
        "Member marks group members of the same role, section, material and length "
        "(see the member schedule)."
    ),
]

ROOF_ROLES = {
    MemberRole.RAFTER,
    MemberRole.STRUT,
    MemberRole.EAVE_STRUT,
    MemberRole.BEAM,
    MemberRole.TRUSS_CHORD,
    MemberRole.TRUSS_WEB,
    MemberRole.OTHER,
}


def _layer(m: Member) -> str:
    if m.role is MemberRole.BRACE:
        return "S-BRACING"
    if m.role in (MemberRole.STRUT, MemberRole.EAVE_STRUT):
        return "S-SECONDARY"
    return "S-MEMBER"


def _fit(
    umin: float, vmin: float, umax: float, vmax: float, box: tuple[float, float, float, float],
    left: float, bottom: float, right: float, top: float,
) -> ViewFrame:  # fmt: skip
    x, y, w, h = box
    return fit_view(
        umin, vmin, umax, vmax, (x + left, y + bottom, w - left - right, h - bottom - top), 0
    )


def _level(z: float, units: str) -> str:
    if units == "US":
        return fmt_length(z, units)
    return ("±" if abs(z) < 0.5 else "+" if z > 0 else "-") + f"{abs(z) / 1000:.3f}"


def _new_sheet(ctx: Context, number: str, title: str) -> Sheet:
    return Sheet(number, title)


def _finish(
    ctx: Context, sheet: Sheet, notes: list[str], materials: list[str] | None = None
) -> Sheet:
    frame(
        sheet, ctx.title, [*COMMON_NOTES, *notes, *ctx.warnings], materials or ctx.materials_list()
    )
    return sheet


# ------------------------------------------------------------------ plan helpers


def _plan_extent(ctx: Context) -> tuple[float, float, float, float]:
    xs = [n.x for n in ctx.nodes.values()]
    ys = [n.y for n in ctx.nodes.values()]
    return min(ys), min(xs), max(ys), max(xs)


def _plan_grids(sheet: Sheet, vf: ViewFrame, ctx: Context) -> float:
    """Grid lines, bubbles and chain dimensions of a plan; returns the paper y
    below the bubbles (for the view title)."""
    g = ctx.grids
    umin, vmin, umax, vmax = _plan_extent(ctx)
    x0, y0 = vf.p(umin, vmin)
    x1, y1 = vf.p(umax, vmax)
    for i, x in enumerate(g.xs):
        _, py = vf.p(0, x)
        sheet.line(x0 - 12, py, x1 + 6, py, "S-GRID")
        grid_bubble(sheet, x0 - 16, py, grid_letter(i))
    for i, y in enumerate(g.ys):
        px, _ = vf.p(y, 0)
        sheet.line(px, y0 - 12, px, y1 + 6, "S-GRID")
        grid_bubble(sheet, px, y0 - 16, str(i + 1))
    for a, b in zip(g.ys, g.ys[1:], strict=False):
        dim(sheet, vf.p(a, vmax), vf.p(b, vmax), 9, b - a, ctx.units)
    if len(g.ys) > 2:
        dim(sheet, vf.p(g.ys[0], vmax), vf.p(g.ys[-1], vmax), 16, g.ys[-1] - g.ys[0], ctx.units)
    for a, b in zip(g.xs, g.xs[1:], strict=False):
        dim(sheet, vf.p(umax, a), vf.p(umax, b), -9, b - a, ctx.units)
    if len(g.xs) > 2:
        dim(sheet, vf.p(umax, g.xs[0]), vf.p(umax, g.xs[-1]), -16, g.xs[-1] - g.xs[0], ctx.units)
    return y0 - 24


def _column_symbol(sheet: Sheet, ctx: Context, m: Member, px: float, py: float, scale: int) -> None:
    """I-section in plan, depth along the frame plane (paper vertical)."""
    p = ctx.props.get(m.section) if m.section else None
    d = (p.d if p and p.d else 300.0) / scale
    bf = (p.bf if p and p.bf else 200.0) / scale
    k = max(1.0, 2.2 / max(d, bf))  # keep the symbol legible at small scales
    d, bf = d * k, bf * k
    tf = max((p.tf if p and p.tf else 10.0) / scale * k, 0.25)
    tw = max((p.tw if p and p.tw else 8.0) / scale * k, 0.2)
    h, b = d / 2, bf / 2
    pts = [
        (-b, -h), (b, -h), (b, -h + tf), (tw / 2, -h + tf), (tw / 2, h - tf), (b, h - tf),
        (b, h), (-b, h), (-b, h - tf), (-tw / 2, h - tf), (-tw / 2, -h + tf), (-b, -h + tf),
    ]  # fmt: skip
    sheet.add(Polyline(tuple((px + u, py + v) for u, v in pts), "S-MEMBER", True, True))


def _columns(ctx: Context) -> list[tuple[Member, float, float]]:
    out = []
    for m in ctx.members:
        if m.role is MemberRole.COLUMN:
            a, b = ctx.ends(m)
            low = a if a.z <= b.z else b
            out.append((m, low.x, low.y))
    return out


def _mark_text(sheet: Sheet, x: float, y: float, s: str, rot: float = 0.0) -> None:
    sheet.text(x, y, s, 1.8, "S-MARK", "middle", rot)


# ------------------------------------------------------------------ GA-01


def column_layout(ctx: Context) -> Sheet:
    sheet = _new_sheet(ctx, "GA-01", "Column and anchor rod layout")
    box = drawing_area(sheet)
    umin, vmin, umax, vmax = _plan_extent(ctx)
    vf = _fit(umin, vmin, umax, vmax, box, 24, 38, 22, 22)
    below = _plan_grids(sheet, vf, ctx)
    bp = saved(ctx.doc, "connections", "base_plate")
    sheet_notes = [
        (
            "Columns are drawn with the section depth in the frame plane (model X). "
            "Check the orientation against the analysis model before setting out."
        ),
        (
            "Footings and pedestals are not designed by this program. Pedestal outlines "
            "shown are those entered in the base plate design."
        ),
    ]
    for m, x, y in _columns(ctx):
        px, py = vf.p(y, x)
        if bp:
            n_, b_ = float(bp["pedestal_n"]) / vf.scale, float(bp["pedestal_b"]) / vf.scale
            sheet.rect(px - b_ / 2, py - n_ / 2, b_, n_, "S-HIDDEN")
            n_, b_ = float(bp["plate_n"]) / vf.scale, float(bp["plate_b"]) / vf.scale
            sheet.rect(px - b_ / 2, py - n_ / 2, b_, n_, "S-PLATE")
        _column_symbol(sheet, ctx, m, px, py, vf.scale)
        _mark_text(sheet, px + 4.5, py + 2.2, ctx.marks[m.id])
        if bp:
            _mark_text(sheet, px + 4.5, py - 3.6, "BP1")
    if bp:
        sheet_notes.append(
            f"BP1: base plate {float(bp['plate_b']):g} x {float(bp['plate_n']):g} x "
            f"{float(bp['plate_thickness']):g} mm with {int(bp.get('rods', 4))} anchor rods "
            f"M{float(bp.get('rod_diameter', 24)):g}; see CD-01 (same detail at every column)."
        )
    else:
        sheet_notes.append("No base plate design saved: anchor rods are not shown.")
    supports = {s.node: s.kind for s in ctx.doc.model.supports}
    kinds: dict[str, int] = {}
    for m, *_ in _columns(ctx):
        a, b = ctx.ends(m)
        low = a if a.z <= b.z else b
        k = supports.get(low.id, "free")
        kinds[k] = kinds.get(k, 0) + 1
    sheet_notes.append(
        "Column bases in the analysis model: " + ", ".join(f"{v} {k}" for k, v in kinds.items())
    )
    view_title(sheet, box[0] + box[2] / 2, below - 4, "Column layout", vf.scale)
    return _finish(ctx, sheet, sheet_notes)


# ------------------------------------------------------------------ GA-02


def _is_roof(ctx: Context, m: Member) -> bool:
    a, b = ctx.ends(m)
    z0 = ctx.z0
    if min(a.z, b.z) <= z0 + TOL:
        return False
    if abs(a.x - b.x) < TOL and abs(a.y - b.y) < TOL:
        return False  # vertical
    return m.role in ROOF_ROLES or m.role is MemberRole.BRACE


def _purlin_lines(ctx: Context, key: str) -> tuple[float, str] | None:
    block = saved(ctx.doc, "purlins", key)
    if not block or not block.get("spacing"):
        return None
    try:
        name = ColdFormedSection.model_validate(block["section"]).name or _cf_name(
            ColdFormedSection.model_validate(block["section"])
        )
    except (KeyError, ValueError):
        name = "cold-formed section"
    return float(block["spacing"]), name


def _cf_name(s: ColdFormedSection) -> str:
    shape = "C" if s.kind == "cf_lipped_c" else "Z"
    return f"{shape}{s.D:g}x{s.B:g}x{s.lip:g}x{s.t:g}"


def roof_plan(ctx: Context) -> Sheet:
    sheet = _new_sheet(ctx, "GA-02", "Roof framing plan")
    box = drawing_area(sheet)
    umin, vmin, umax, vmax = _plan_extent(ctx)
    vf = _fit(umin, vmin, umax, vmax, box, 24, 38, 22, 22)
    below = _plan_grids(sheet, vf, ctx)
    notes: list[str] = []
    for m, x, y in _columns(ctx):
        px, py = vf.p(y, x)
        _column_symbol(sheet, ctx, m, px, py, vf.scale)
    roof = [m for m in ctx.members if _is_roof(ctx, m)]
    for m in roof:
        a, b = ctx.ends(m)
        p1, p2 = vf.p(a.y, a.x), vf.p(b.y, b.x)
        sheet.line(*p1, *p2, _layer(m))
    for m in roof:
        a, b = ctx.ends(m)
        p1, p2 = vf.p(a.y, a.x), vf.p(b.y, b.x)
        t = 0.3 if m.role is MemberRole.BRACE else 0.5
        mx, my = p1[0] + (p2[0] - p1[0]) * t, p1[1] + (p2[1] - p1[1]) * t
        ang = math.degrees(math.atan2(p2[1] - p1[1], p2[0] - p1[0]))
        if ang > 90.01 or ang <= -89.99:
            ang -= 180 if ang > 0 else -180
        r = math.radians(ang)
        _mark_text(sheet, mx - math.sin(r) * 1.0, my + math.cos(r) * 1.0, ctx.marks[m.id], ang)
    pur = _purlin_lines(ctx, "roof")
    if pur:
        s, name = pur
        y0 = ctx.grids.ys[0]
        xs: list[float] = []
        for m in roof:
            if m.role is not MemberRole.RAFTER:
                continue
            a, b = ctx.ends(m)
            if abs(a.y - y0) > TOL or abs(b.y - y0) > TOL:
                continue
            lo, hi = (a, b) if (a.z, a.x) <= (b.z, b.x) else (b, a)
            ls = math.dist((lo.x, lo.z), (hi.x, hi.z))
            k = 1
            while k * s <= ls - 0.3 * s:
                xs.append(lo.x + (hi.x - lo.x) * k * s / ls)
                k += 1
        for x in xs:
            sheet.line(*vf.p(umin, x), *vf.p(umax, x), "S-PURLIN")
        if xs:
            px, py = vf.p((ctx.grids.ys[0] + ctx.grids.ys[1]) / 2, xs[0])
            sheet.text(px, py + 0.8, "PU", 1.8, "S-MARK", "middle")
        notes.append(
            f"PU: purlins {name} at {fmt_length(s, ctx.units)} centres measured along the "
            "slope from the low end of each rafter (the purlin design spacing). Final "
            "purlin setting out, laps and sag rods by the detailer."
        )
    else:
        notes.append("No roof purlin design saved: purlin lines are not shown.")
    view_title(sheet, box[0] + box[2] / 2, below - 4, "Roof framing plan", vf.scale)
    return _finish(ctx, sheet, notes)


# ------------------------------------------------------------------ GA-03


def _wall_members(ctx: Context, x: float) -> list[Member]:
    out = []
    for m in ctx.members:
        a, b = ctx.ends(m)
        if abs(a.x - x) <= TOL and abs(b.x - x) <= TOL:
            out.append(m)
    return out


def _elevation(
    sheet: Sheet,
    ctx: Context,
    members: list[Member],
    box: tuple[float, float, float, float],
    title: str,
    girts: tuple[float, str] | None,
    mirror: bool = False,
) -> None:
    """Elevation of a side wall (u = model Y, mirrored when viewed from the
    other side, v = Z)."""
    sg = -1.0 if mirror else 1.0
    pts = [(sg * n.y, n.z) for m in members for n in ctx.ends(m)]
    umin, umax = min(p[0] for p in pts), max(p[0] for p in pts)
    vmin, vmax = min(p[1] for p in pts), max(p[1] for p in pts)
    vf = _fit(umin, vmin, umax, vmax, box, 14, 30, 30, 18)
    for m in members:
        a, b = ctx.ends(m)
        sheet.line(*vf.p(sg * a.y, a.z), *vf.p(sg * b.y, b.z), _layer(m))
    for m in members:
        a, b = ctx.ends(m)
        p1, p2 = vf.p(sg * a.y, a.z), vf.p(sg * b.y, b.z)
        t = 0.3 if m.role is MemberRole.BRACE else 0.5
        mx, my = p1[0] + (p2[0] - p1[0]) * t, p1[1] + (p2[1] - p1[1]) * t
        ang = math.degrees(math.atan2(p2[1] - p1[1], p2[0] - p1[0]))
        if ang > 90.01 or ang <= -89.99:
            ang -= 180 if ang > 0 else -180
        r = math.radians(ang)
        _mark_text(sheet, mx - math.sin(r) * 1.0, my + math.cos(r) * 1.0, ctx.marks[m.id], ang)
    gx0, gy0 = vf.p(umin, vmin)
    gx1, gy1 = vf.p(umax, vmax)
    sheet.line(gx0 - 8, gy0, gx1 + 8, gy0, "S-SUPPORT")
    for i in range(int((gx1 - gx0 + 16) / 2.5)):  # ground hatch
        x = gx0 - 8 + i * 2.5
        sheet.line(x, gy0, x - 1.5, gy0 - 1.5, "S-SUPPORT")
    for y in ctx.grids.ys:
        if umin - TOL <= sg * y <= umax + TOL:
            px, _ = vf.p(sg * y, 0)
            sheet.line(px, gy0 - 3, px, gy1 + 4, "S-GRID")
            grid_bubble(sheet, px, gy0 - 11, ctx.grids.number(y) or "")
    if girts:
        s, _name = girts
        k = 1
        while vmin + k * s <= vmax - 0.3 * s:
            py = vf.p(0, vmin + k * s)[1]
            sheet.line(gx0, py, gx1, py, "S-PURLIN")
            k += 1
        if k > 1:
            sheet.text(gx0 - 9, vf.p(0, vmin + s)[1] - 0.6, "GT", 1.8, "S-MARK", "end")
    dim(sheet, (gx1, gy0), (gx1, gy1), -12, vmax - vmin, ctx.units)
    for z, label in ((vmin, "BASE"), (vmax, "EAVE")):
        py = vf.p(0, z)[1]
        sheet.line(gx1 + 18, py, gx1 + 26, py, "S-ANNO")
        sheet.add(
            Polyline(
                ((gx1 + 19, py), (gx1 + 20.2, py + 1.6), (gx1 + 17.8, py + 1.6)),
                "S-ANNO",
                True,
                True,
            )
        )
        sheet.text(gx1 + 21, py + 0.8, f"{label} {_level(z, ctx.units)}", 1.8, "S-ANNO")
    view_title(sheet, box[0] + box[2] / 2, gy0 - 21, title, vf.scale)


def wall_elevations(ctx: Context) -> Sheet:
    sheet = _new_sheet(ctx, "GA-03", "Side wall elevations")
    x, y, w, h = drawing_area(sheet)
    walls = [ctx.grids.xs[0], ctx.grids.xs[-1]]
    girts = _purlin_lines(ctx, "wall")
    for i, wx in enumerate(walls):
        members = _wall_members(ctx, wx)
        if not members:
            continue
        sub = (x, y + h / 2 * (1 - i), w, h / 2)
        letter = ctx.grids.letter(wx) or ""
        _elevation(sheet, ctx, members, sub, f"Side wall elevation on grid {letter}", girts, i == 1)
    notes = ["Elevations are viewed from outside the building."]
    if girts:
        s, name = girts
        notes.append(
            f"GT: girts {name} at {fmt_length(s, ctx.units)} centres from the base (the "
            "girt design spacing). Openings, sag rods and final setting out by the detailer."
        )
    else:
        notes.append("No wall girt design saved: girt lines are not shown.")
    return _finish(ctx, sheet, notes)


# ------------------------------------------------------------------ GA-04


def _frame_members(ctx: Context) -> tuple[list[Member], float]:
    y0 = ctx.grids.ys[0] if ctx.grids.ys else 0.0
    out = []
    for m in ctx.members:
        a, b = ctx.ends(m)
        if abs(a.y - y0) <= TOL and abs(b.y - y0) <= TOL:
            out.append(m)
    return out, y0


def _frame_signature(ctx: Context, y: float) -> list[tuple[float, ...]]:
    sig = []
    for m in ctx.members:
        a, b = ctx.ends(m)
        if abs(a.y - y) <= TOL and abs(b.y - y) <= TOL:
            sig.append((round(a.x), round(a.z), round(b.x), round(b.z), hash(m.section) % 997))
    return sorted(sig)


def frame_section(ctx: Context) -> Sheet:
    sheet = _new_sheet(ctx, "GA-04", "Typical frame section")
    box = drawing_area(sheet)
    members, y0 = _frame_members(ctx)
    pts = [(n.x, n.z) for m in members for n in ctx.ends(m)]
    umin, umax = min(p[0] for p in pts), max(p[0] for p in pts)
    vmin, vmax = min(p[1] for p in pts), max(p[1] for p in pts)
    vf = _fit(umin, vmin, umax, vmax, box, 30, 42, 40, 20)
    for m in members:
        a, b = ctx.ends(m)
        sheet.line(*vf.p(a.x, a.z), *vf.p(b.x, b.z), _layer(m))
    for m in members:
        a, b = ctx.ends(m)
        p1, p2 = vf.p(a.x, a.z), vf.p(b.x, b.z)
        mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        ang = math.degrees(math.atan2(p2[1] - p1[1], p2[0] - p1[0]))
        if ang > 90.01 or ang <= -89.99:
            ang -= 180 if ang > 0 else -180
        r = math.radians(ang)
        _mark_text(sheet, mx - math.sin(r) * 1.2, my + math.cos(r) * 1.2, ctx.marks[m.id], ang)
        label = ctx.section_name(m.section)
        sheet.text(
            mx + math.sin(r) * 3.2, my - math.cos(r) * 3.2, label, 1.6, "S-ANNO", "middle", ang
        )
        if m.role is MemberRole.RAFTER and abs(b.x - a.x) > TOL:
            deg = math.degrees(math.atan2(abs(b.z - a.z), abs(b.x - a.x)))
            if deg > 0.05:
                sheet.text(mx - math.sin(r) * 4.6, my + math.cos(r) * 4.6,
                           f"SLOPE {deg:.2f}° ({math.tan(math.radians(deg)) * 100:.1f}%)",
                           1.6, "S-ANNO", "middle", ang)  # fmt: skip
    # supports
    kinds = {s.node: s.kind for s in ctx.doc.model.supports}
    for nid, kind in kinds.items():
        n = ctx.nodes.get(nid)
        if n is None or abs(n.y - y0) > TOL:
            continue
        px, py = vf.p(n.x, n.z)
        if kind == "fixed":
            sheet.line(px - 3, py, px + 3, py, "S-SUPPORT")
            for i in range(5):
                sheet.line(px - 3 + i * 1.5, py, px - 4.5 + i * 1.5, py - 1.5, "S-SUPPORT")
        else:
            sheet.add(
                Polyline(((px, py), (px - 2.2, py - 3), (px + 2.2, py - 3)), "S-SUPPORT", True)
            )
            sheet.line(px - 3.2, py - 3, px + 3.2, py - 3, "S-SUPPORT")
    _, gy0 = vf.p(umin, vmin)
    gx1, gy1 = vf.p(umax, vmax)
    xs = [x for x in ctx.grids.xs if umin - TOL <= x <= umax + TOL] or [umin, umax]
    for x in xs:
        px, _ = vf.p(x, 0)
        sheet.line(px, gy0 - 24, px, gy1 + 4, "S-GRID")
        grid_bubble(sheet, px, gy0 - 28, ctx.grids.letter(x) or "")
    for xa, xb in itertools.pairwise(xs):
        dim(sheet, vf.p(xa, vmin), vf.p(xb, vmin), -8, xb - xa, ctx.units)
    if len(xs) > 2:
        dim(sheet, vf.p(xs[0], vmin), vf.p(xs[-1], vmin), -15, xs[-1] - xs[0], ctx.units)
    # heights: left column top and the highest point
    cols = [m for m in members if m.role is MemberRole.COLUMN]
    levels = {vmin: "BASE", vmax: "TOP OF FRAME"}
    if cols:
        left = min(cols, key=lambda m: min(ctx.ends(m)[0].x, ctx.ends(m)[1].x))
        zt = max(n.z for n in ctx.ends(left))
        xl = ctx.ends(left)[0].x
        dim(sheet, vf.p(xl, vmin), vf.p(xl, zt), 12, zt - vmin, ctx.units)
        if abs(zt - vmax) > TOL:
            levels[zt] = "EAVE"
    for z, label in sorted(levels.items()):
        py = vf.p(0, z)[1]
        sheet.line(gx1 + 14, py, gx1 + 24, py, "S-ANNO")
        sheet.add(
            Polyline(
                ((gx1 + 15, py), (gx1 + 16.2, py + 1.6), (gx1 + 13.8, py + 1.6)),
                "S-ANNO",
                True,
                True,
            )
        )
        sheet.text(gx1 + 17, py + 0.8, f"{label} {_level(z, ctx.units)}", 1.8, "S-ANNO")
        if label != "BASE":  # dashed line from the rightmost point at that level
            at = [n.x for m in members for n in ctx.ends(m) if abs(n.z - z) <= TOL]
            sheet.line(vf.p(max(at), z)[0] + 1, py, gx1 + 13, py, "S-HIDDEN")
    num = ctx.grids.number(y0)
    title = f"Frame on grid {num}" if num and ctx.is_3d else "Frame elevation"
    view_title(sheet, box[0] + box[2] / 2, gy0 - 38, title, vf.scale)
    notes: list[str] = []
    if ctx.is_3d:
        ref = _frame_signature(ctx, y0)
        same = [ctx.grids.number(y) or "" for y in ctx.grids.ys if _frame_signature(ctx, y) == ref]
        other = [ctx.grids.number(y) or "" for y in ctx.grids.ys if _frame_signature(ctx, y) != ref]
        notes.append("Frames with the same geometry and sections: grids " + ", ".join(same) + ".")
        if other:
            notes.append(
                "Frames on grids " + ", ".join(other) + " differ from this frame and are "
                "not drawn on this sheet: see the model and the member schedule."
            )
    notes.append("Supports as in the analysis model (pinned or fixed base).")
    return _finish(ctx, sheet, notes)


# ------------------------------------------------------------------ GA-05 schedules

Block = tuple[str, list[str], list[float], list[list[str]]]


def _schedule_blocks(ctx: Context) -> tuple[list[Block], float | None]:
    units = ctx.units
    wunit = "lb" if units == "US" else "kg"
    k = 2.20462 if units == "US" else 1.0
    rows: list[list[str]] = []
    total = 0.0
    complete = True
    for r in ctx.mark_rows:
        mpm = ctx.mass_per_m(r.section, r.material)
        qty = len(r.members)
        if mpm is None:
            complete = False
            unit_s, tot_s = "-", "-"
        else:
            tot = mpm * r.length / 1000 * qty
            total += tot
            unit_s = f"{mpm * k / (3.28084 if units == 'US' else 1):.1f}"
            tot_s = f"{tot * k:,.0f}"
        rows.append([
            r.mark, ROLE_NAME_SHORT[r.role], ctx.section_name(r.section),
            ctx.material_name(r.material), fmt_length(r.length, units), str(qty), unit_s, tot_s,
        ])  # fmt: skip
    rows.append(["", "", "", "", "", "", "TOTAL", f"{total * k:,.0f}" + ("" if complete else " *")])
    unit_hdr = "lb/ft" if units == "US" else "kg/m"
    blocks: list[Block] = [
        (
            "MEMBER SCHEDULE",
            ["Mark", "Role", "Section", "Material", "Length", "Qty", unit_hdr, f"Total {wunit}"],
            [16, 24, 46, 46, 24, 12, 18, 26],
            rows,
        )
    ]
    srows: list[list[str]] = []
    used = {m.section for m in ctx.members if m.section}
    for sid, s in ctx.sections.items():
        if sid not in used:
            continue
        p = ctx.props.get(sid)

        def f(v: float | None) -> str:
            return "-" if v is None else f"{v:.1f}"

        srows.append([
            sid, ctx.section_name(sid), s.kind, f(p.d if p else None), f(p.bf if p else None),
            f(p.tw if p else None), f(p.tf if p else None), f"{p.A:,.0f}" if p else "-",
            (p.source if p else "not resolved")[:40],
        ])  # fmt: skip
    blocks.append(
        (
            "SECTION SCHEDULE (mm, mm²)",
            ["ID", "Designation", "Type", "d", "bf", "tw", "tf", "A", "Source"],
            [20, 34, 22, 16, 16, 14, 14, 20, 56],
            srows,
        )
    )
    return blocks, total if complete else None


ROLE_NAME_SHORT = {
    MemberRole.COLUMN: "Column",
    MemberRole.RAFTER: "Rafter",
    MemberRole.BEAM: "Beam",
    MemberRole.BRACE: "Bracing",
    MemberRole.EAVE_STRUT: "Eave strut",
    MemberRole.STRUT: "Strut",
    MemberRole.TRUSS_CHORD: "Chord",
    MemberRole.TRUSS_WEB: "Web",
    MemberRole.OTHER: "Other",
}


def schedules(ctx: Context) -> list[Sheet]:
    blocks, total = _schedule_blocks(ctx)
    sheets: list[Sheet] = []
    row_h = 5.5

    def new() -> tuple[Sheet, float, float, float]:
        n = len(sheets) + 1
        number = "GA-05" if n == 1 else f"GA-05.{n}"
        s = _new_sheet(ctx, number, "Member and section schedules")
        sheets.append(s)
        x, y, _, h = drawing_area(s)
        return s, x + 4, y + h - 4, y + 4

    sheet, x, top, bottom = new()
    from steel_engine.drawings.sheet import table

    for title, headers, widths, rows in blocks:
        rest = rows
        first = True
        while rest:
            avail = int((top - 10 - bottom) / row_h) - 1
            if avail < 3:
                sheet, x, top, bottom = new()
                continue
            chunk, rest = rest[:avail], rest[avail:]
            sheet.text(
                x, top - 4, title + ("" if first else " (continued)"), 2.8, "S-ANNO", bold=True
            )
            top = table(sheet, x, top - 7, headers, widths, chunk, row_h, 2.1) - 8
            first = False
    notes = [
        (
            "Weights = gross area × density × node-to-node length; connection material, "
            "purlins, girts, bolts and welds are not included."
        ),
    ]
    if total is None:
        notes.append("* Total excludes members whose section or material is not resolved.")
    for s in sheets:
        _finish(ctx, s, notes)
    return sheets


Builder = Callable[[Context], Sheet]
