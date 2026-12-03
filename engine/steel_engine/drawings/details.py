"""Typical connection details, drawn only from saved connection designs.

Every dimension on these sheets is an input of a connection design that the
program checks (Phase 6). Items the program does not design are labelled
"BY ENGINEER" instead of being given a size. The design is re-run when the
sheet is built and its status is printed on the sheet.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import ValidationError

from steel_engine.connections import chapter_j as j
from steel_engine.connections.base_plate import BasePlateInput, design_base_plate
from steel_engine.connections.common import ConnectionError, ConnectionResult
from steel_engine.connections.end_plate import EndPlateInput, design_end_plate
from steel_engine.connections.gusset import GussetInput, design_gusset
from steel_engine.connections.shear_tab import ShearTabInput, design_shear_tab
from steel_engine.drawings.context import Context, saved
from steel_engine.drawings.core import Circle, Polyline, Sheet, ViewFrame, fit_view, fmt_length
from steel_engine.drawings.sheet import dim, drawing_area, frame, table, view_title
from steel_engine.materials import material_by_id

Box = tuple[float, float, float, float]

DETAIL_NOTES = [
    (
        "Detail drawn from the saved connection design: every dimension shown is a "
        "design input checked by the program."
    ),
    (
        "Items marked BY ENGINEER are not designed by this program and must be sized "
        "and detailed by the engineer of record."
    ),
    "Bolt holes are standard holes (AISC 360-22 Table J3.3M) unless noted.",
]


# ------------------------------------------------------------------ helpers


def _n(v: float) -> str:
    """Dimension value for notes and tables: at most one decimal."""
    return f"{v:.1f}".rstrip("0").rstrip(".")


def _mat(mid: str) -> str:
    m = material_by_id(mid)
    return f"{m.name}" if m else mid


def _hole(bolt: str) -> float:
    b = j.BOLT_SIZES.get(bolt)
    return b.hole if b else 0.0


def _bolt_desc(n: int, bolt: str, group: str, excluded: bool) -> str:
    th = "X" if excluded else "N"
    return f"{n} No. {bolt} Group {group}-{th} bolts in {_n(_hole(bolt))} mm dia. holes"


def _hole_mark(sheet: Sheet, x: float, y: float, r: float) -> None:
    sheet.add(Circle(x, y, r, "S-BOLT"))
    c = r * 1.6
    sheet.line(x - c, y, x + c, y, "S-CENTER")
    sheet.line(x, y - c, x, y + c, "S-CENTER")


def _bolt_side(sheet: Sheet, x0: float, x1: float, y: float, d: float) -> None:
    """Bolt seen from the side between paper x0 and x1, with head and nut."""
    h = max(d * 0.85, 0.6)
    sheet.line(x0, y + d / 2, x1, y + d / 2, "S-BOLT")
    sheet.line(x0, y - d / 2, x1, y - d / 2, "S-BOLT")
    for x, s in ((x0, -1), (x1, 1)):
        sheet.rect(min(x, x + s * h * 0.7), y - h, h * 0.7, 2 * h, "S-BOLT")
    sheet.line(x0 - 1.5 * h, y, x1 + 1.5 * h, y, "S-CENTER")


def weld_symbol(
    sheet: Sheet,
    tip: tuple[float, float],
    size: str,
    both: bool = True,
    tail: str = "",
    cjp: bool = False,
    up: bool = True,
    left: bool = False,
) -> None:
    """Fillet (or CJP groove noted in the tail) weld symbol with an arrow to
    `tip`; the fillet triangle is drawn on the arrow side, and on both sides
    when `both`."""
    sx = -1 if left else 1
    ex, ey = tip[0] + sx * 7, tip[1] + (7 if up else -7)
    sheet.line(*tip, ex, ey, "S-ANNO")
    ang = math.atan2(ey - tip[1], ex - tip[0])
    a1, a2 = ang + 0.35, ang - 0.35
    sheet.add(
        Polyline(
            (tip, (tip[0] + 2 * math.cos(a1), tip[1] + 2 * math.sin(a1)),
             (tip[0] + 2 * math.cos(a2), tip[1] + 2 * math.sin(a2))),
            "S-ANNO", True, True,
        )
    )  # fmt: skip
    rx = ex + sx * 18
    sheet.line(ex, ey, rx, ey, "S-ANNO")
    sym = ex + sx * 7
    if cjp:  # bevel groove: vertical leg and 45° leg
        sheet.line(sym, ey, sym, ey - 2.4, "S-ANNO")
        sheet.line(sym, ey, sym + 2.4, ey - 2.4, "S-ANNO")
        if both:
            sheet.line(sym, ey, sym, ey + 2.4, "S-ANNO")
            sheet.line(sym, ey, sym + 2.4, ey + 2.4, "S-ANNO")
    else:
        sheet.add(Polyline(((sym, ey), (sym, ey - 2.4), (sym + 2.4, ey)), "S-ANNO", True))
        sheet.text(sym - 0.8, ey - 2.4, size, 1.8, "S-ANNO", "end")
        if both:
            sheet.add(Polyline(((sym, ey), (sym, ey + 2.4), (sym + 2.4, ey)), "S-ANNO", True))
            sheet.text(sym - 0.8, ey + 0.6, size, 1.8, "S-ANNO", "end")
    if tail:
        sheet.line(rx, ey, rx + sx * 2, ey + 2, "S-ANNO")
        sheet.line(rx, ey, rx + sx * 2, ey - 2, "S-ANNO")
        sheet.text(rx + sx * 3, ey - 0.8, tail, 1.8, "S-ANNO", "start" if sx > 0 else "end")


def leader(sheet: Sheet, tip: tuple[float, float], to: tuple[float, float], text: str) -> None:
    sheet.line(*tip, *to, "S-ANNO")
    sheet.add(Circle(tip[0], tip[1], 0.45, "S-ANNO", True))
    right = to[0] >= tip[0]
    sheet.line(to[0], to[1], to[0] + (4 if right else -4), to[1], "S-ANNO")
    sheet.text(to[0] + (5 if right else -5), to[1] - 0.8, text, 1.9, "S-ANNO",
               "start" if right else "end")  # fmt: skip


def break_line(sheet: Sheet, x0: float, y0: float, x1: float, y1: float) -> None:
    """Straight break line with a zig-zag at mid-length."""
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy) or 1.0
    ux, uy = dx / ln, dy / ln
    nx, ny = -uy, ux
    pts = (
        (x0 - ux * 2, y0 - uy * 2),
        (mx - ux * 1.5, my - uy * 1.5),
        (mx - ux * 0.5 + nx * 2, my - uy * 0.5 + ny * 2),
        (mx + ux * 0.5 - nx * 2, my + uy * 0.5 - ny * 2),
        (mx + ux * 1.5, my + uy * 1.5),
        (x1 + ux * 2, y1 + uy * 2),
    )
    sheet.add(Polyline(pts, "S-ANNO"))


def _status(res: ConnectionResult) -> list[str]:
    ratio = f", ratio {res.ratio:.3f}" if res.ratio is not None else ""
    lines = [f"Design check: {res.status}{ratio}", res.label]
    if res.governing:
        lines.append(f"Governing: {res.governing}")
    return lines


def _data_block(sheet: Sheet, box: Box, rows: list[list[str]], res: ConnectionResult) -> float:
    """Design data table along the bottom of the drawing area; returns its top."""
    x, y, w, _ = box
    status = _status(res)
    rows = [*rows, *[["Result" if i == 0 else "", s] for i, s in enumerate(status)]]
    top = y + 4 + (len(rows) + 1) * 5.2
    sheet.text(x + 4, top + 3, "DESIGN DATA", 2.6, "S-ANNO", bold=True)
    table(sheet, x + 4, top, ["Item", "Value"], [40, 142], rows, 5.2, 2.0)
    if res.status != "PASS":
        sheet.rect(x + w - 92, y + 4, 88, 14, "S-BORDER")
        sheet.text(x + w - 48, y + 12.5, "NOT FOR FABRICATION", 3.4, "S-ANNO", "middle", bold=True)
        sheet.text(x + w - 48, y + 7, f"design check: {res.status}", 2.2, "S-ANNO", "middle")
    return top + 8


def _fit(box: Box, u0: float, v0: float, u1: float, v1: float, pad: Box) -> ViewFrame:
    x, y, w, h = box
    left, bottom, right, top = pad
    return fit_view(u0, v0, u1, v1, (x + left, y + bottom, w - left - right, h - bottom - top), 0)


def _finish(
    ctx: Context, sheet: Sheet, notes: list[str], mats: list[str], res: ConnectionResult
) -> Sheet:
    extra = [f"Warning: {w}" for w in res.warnings]
    extra += [f"Not checked: {n}" for n in res.not_checked]
    if res.status != "PASS":
        extra.insert(0, f"The connection design check is {res.status}: this detail is not "
                        "for fabrication until the design passes.")  # fmt: skip
    frame(sheet, ctx.title, [*DETAIL_NOTES, *notes, *extra], sorted(set(mats)))
    return sheet


def _views(sheet: Sheet, split: float = 0.55) -> tuple[Box, Box, Box]:
    x, y, w, h = drawing_area(sheet)
    data_h = 62.0
    vy, vh = y + data_h, h - data_h
    return (x, vy, w * split, vh), (x + w * split, vy, w * (1 - split), vh), (x, y, w, data_h)


def _kn(n: float) -> str:
    return f"{n / 1e3:,.1f} kN"


# ------------------------------------------------------------------ CD-01 base plate


def base_plate_detail(ctx: Context, inp: BasePlateInput, res: ConnectionResult) -> Sheet:
    sheet = Sheet("CD-01", "Typical column base plate detail")
    left, right, data = _views(sheet, 0.5)
    u = ctx.units
    B, N, t = inp.plate_b, inp.plate_n, inp.plate_thickness
    d, bf, tw = inp.column_depth, inp.column_flange_width, inp.column_web
    tf = max(1.5 * tw, 8.0)  # outline only; flange thickness is not a base plate input
    # ---- plan: u along N (column depth), v along B
    pb, pn = inp.pedestal_b, inp.pedestal_n
    vf = _fit(left, -pn / 2, -pb / 2, pn / 2, pb / 2, (16, 30, 16, 16))
    P = vf.p
    x0, y0 = P(-pn / 2, -pb / 2)
    x1, y1 = P(pn / 2, pb / 2)
    sheet.rect(x0, y0, x1 - x0, y1 - y0, "S-HIDDEN")
    a0, b0 = P(-N / 2, -B / 2)
    a1, b1 = P(N / 2, B / 2)
    sheet.rect(a0, b0, a1 - a0, b1 - b0, "S-PLATE")
    col = [
        (-d / 2, -bf / 2), (-d / 2 + tf, -bf / 2), (-d / 2 + tf, -tw / 2), (d / 2 - tf, -tw / 2),
        (d / 2 - tf, -bf / 2), (d / 2, -bf / 2), (d / 2, bf / 2), (d / 2 - tf, bf / 2),
        (d / 2 - tf, tw / 2), (-d / 2 + tf, tw / 2), (-d / 2 + tf, bf / 2), (-d / 2, bf / 2),
    ]  # fmt: skip
    sheet.add(Polyline(tuple(P(a, b) for a, b in col), "S-MEMBER", True))
    per = inp.rods // 2
    us = [(i - (per - 1) / 2) * inp.rod_pitch for i in range(per)]
    vs = [-inp.rod_gauge / 2, inp.rod_gauge / 2]
    for uu in us:
        for vv in vs:
            _hole_mark(sheet, *P(uu, vv), inp.rod_diameter / 2 / vf.scale)
    dim(sheet, P(-N / 2, -B / 2), P(N / 2, -B / 2), -7, N, u)
    dim(sheet, P(-pn / 2, -pb / 2), P(pn / 2, -pb / 2), -14, pn, u)
    dim(sheet, P(N / 2, -B / 2), P(N / 2, B / 2), -7, B, u)
    dim(sheet, P(pn / 2, -pb / 2), P(pn / 2, pb / 2), -14, pb, u)
    dim(sheet, P(-N / 2, vs[0]), P(-N / 2, vs[1]), 8, inp.rod_gauge, u)
    if per > 1:
        dim(sheet, P(us[0], B / 2), P(us[-1], B / 2), 7, us[-1] - us[0], u)
    dim(sheet, P(-N / 2, B / 2), P(us[0], B / 2), 7, us[0] + N / 2, u)
    leader(
        sheet, P(us[-1], vs[1]), (x1 + 2, y1 + 6), f"{inp.rods} ANCHOR RODS M{_n(inp.rod_diameter)}"
    )
    view_title(sheet, left[0] + left[2] / 2, y0 - 22, "Plan on base plate", vf.scale)
    # ---- section through the rods (u along N, v up, top of concrete at 0)
    grout = 40.0 if inp.grout_pad else 0.0
    rod_up = grout + t + 1.6 * inp.rod_diameter
    head_w = math.sqrt(4 * (inp.bearing_area + math.pi * inp.rod_diameter**2 / 4) / math.pi)
    depth_shown = min(inp.concrete_depth, inp.embedment + 0.6 * pn)
    col_h = 0.8 * N
    vf2 = _fit(right, -pn / 2, -depth_shown, pn / 2, grout + t + col_h, (20, 30, 34, 14))
    Q = vf2.p
    c0, c1 = Q(-pn / 2, -depth_shown), Q(pn / 2, 0)
    sheet.line(c0[0], c1[1], c1[0], c1[1], "S-SUPPORT")
    sheet.line(c0[0], c0[1], c0[0], c1[1], "S-SUPPORT")
    sheet.line(c1[0], c0[1], c1[0], c1[1], "S-SUPPORT")
    if depth_shown < inp.concrete_depth:
        break_line(sheet, c0[0], c0[1], c1[0], c0[1])
    else:
        sheet.line(c0[0], c0[1], c1[0], c0[1], "S-SUPPORT")
    if grout:
        g0, g1 = Q(-N / 2 - 30, 0), Q(N / 2 + 30, grout)
        sheet.rect(g0[0], g0[1], g1[0] - g0[0], g1[1] - g0[1], "S-HIDDEN")
        leader(sheet, ((g0[0] + g1[0]) / 2 - 8, (g0[1] + g1[1]) / 2), (c0[0] - 4, g1[1] + 8),
               "GROUT PAD: BY ENGINEER")  # fmt: skip
    p0, p1 = Q(-N / 2, grout), Q(N / 2, grout + t)
    sheet.rect(p0[0], p0[1], p1[0] - p0[0], p1[1] - p0[1], "S-PLATE", True)
    for side in (-1, 1):
        fa, fb = Q(side * d / 2, grout + t), Q(side * (d / 2 - tf), grout + t + col_h)
        sheet.rect(min(fa[0], fb[0]), fa[1], abs(fb[0] - fa[0]), fb[1] - fa[1], "S-MEMBER")
    top_l, top_r = Q(-d / 2, grout + t + col_h), Q(d / 2, grout + t + col_h)
    break_line(sheet, top_l[0], top_l[1], top_r[0], top_r[1])
    rr = inp.rod_diameter / 2
    for uu in us:
        r0, r1 = Q(uu - rr, -inp.embedment), Q(uu + rr, rod_up)
        sheet.rect(r0[0], r0[1], r1[0] - r0[0], r1[1] - r0[1], "S-BOLT")
        h0, h1 = (
            Q(uu - head_w / 2, -inp.embedment - 0.6 * inp.rod_diameter),
            Q(uu + head_w / 2, -inp.embedment),
        )
        sheet.rect(h0[0], h0[1], h1[0] - h0[0], h1[1] - h0[1], "S-BOLT", True)
        n0, n1 = (
            Q(uu - 0.9 * inp.rod_diameter, grout + t),
            Q(uu + 0.9 * inp.rod_diameter, grout + t + 0.9 * inp.rod_diameter),
        )
        sheet.rect(n0[0], n0[1], n1[0] - n0[0], n1[1] - n0[1], "S-BOLT")
    rx = us[-1]
    dim(sheet, Q(rx, -inp.embedment), Q(rx, 0), -(c1[0] - Q(rx, 0)[0]) - 8, inp.embedment, u)
    sheet.text(c1[0] + 10, Q(0, -inp.embedment / 2)[1] - 4, "hef", 1.8, "S-ANNO")
    dim(sheet, Q(N / 2, grout), Q(N / 2, grout + t), -(c1[0] - Q(N / 2, 0)[0]) - 16, t, u)
    dim(sheet, Q(-d / 2, grout + t + col_h * 0.6), Q(d / 2, grout + t + col_h * 0.6), 4, d, u)
    weld_symbol(sheet, Q(d / 2, grout + t), "", both=False, tail="BY ENGINEER", up=True)
    leader(sheet, Q(us[0], -inp.embedment - 0.3 * inp.rod_diameter), (c0[0] - 4, Q(0, -inp.embedment)[1] - 8),
           f"HEADED ROD, Abrg = {_n(inp.bearing_area)} mm²")  # fmt: skip
    view_title(sheet, right[0] + right[2] / 2, c0[1] - 14, "Section through anchor rods", vf2.scale)
    # ---- data
    rows = [
        ["Base plate", f"{_n(B)} x {_n(N)} x {_n(t)} mm, {_mat(inp.plate_material)}"],
        ["Column", f"d = {_n(d)}, bf = {_n(bf)}, tw = {_n(tw)} mm (outline)"],
        ["Anchor rods", (f"{inp.rods} No. M{_n(inp.rod_diameter)} ASTM {inp.rod_grade}, headed, "
                        f"hef = {_n(inp.embedment)} mm")],
        ["Concrete", (f"f'c = {_n(inp.fc)} MPa, {'cracked' if inp.cracked else 'uncracked'}, "
                     f"pedestal {_n(pb)} x {_n(pn)}, ha = {_n(inp.concrete_depth)} mm")],
        ["Loads (" + inp.method + ")", (f"compression {_kn(inp.compression)}, uplift "
                                      f"{_kn(inp.tension)}, shear {_kn(inp.shear)}")],
    ]  # fmt: skip
    _data_block(sheet, data, rows, res)
    notes = [
        "Column flange thickness is drawn as an outline only (not a base plate input).",
        (
            "Grout thickness, rod projection, nuts, washers and rod hole sizes are "
            "BY ENGINEER (AISC Manual Table 14-2 gives recommended hole sizes)."
        ),
        "Column to base plate weld: BY ENGINEER (not designed by this program).",
    ]
    mats = [f"Base plate: {_mat(inp.plate_material)}", f"Anchor rods: ASTM {inp.rod_grade}",
            f"Concrete: f'c = {_n(inp.fc)} MPa"]  # fmt: skip
    return _finish(ctx, sheet, notes, mats, res)


# ------------------------------------------------------------------ CD-02 end plate


def end_plate_detail(ctx: Context, inp: EndPlateInput, res: ConnectionResult) -> Sheet:
    sheet = Sheet("CD-02", f"Typical moment end plate detail ({inp.configuration})")
    left, right, data = _views(sheet, 0.45)
    u = ctx.units
    d, bf, tf, tw = inp.beam_depth, inp.beam_flange_width, inp.beam_flange_thickness, inp.beam_web
    bp, tp, g = inp.plate_width, inp.plate_thickness, inp.gauge
    ext = inp.pf_outer + inp.edge + (inp.pb if inp.configuration == "8ES" else 0.0)
    hp = d + 2 * ext
    rows_v = [d / 2 + inp.pf_outer, d / 2 - tf - inp.pf_inner]
    if inp.configuration == "8ES":
        rows_v = [
            d / 2 + inp.pf_outer + inp.pb,
            *rows_v[:1],
            *rows_v[1:],
            d / 2 - tf - inp.pf_inner - inp.pb,
        ]
    all_rows = rows_v + [-v for v in rows_v]
    hole = _hole(inp.bolt)
    # ---- front view of the plate
    vf = _fit(left, -bp / 2, -hp / 2, bp / 2, hp / 2, (26, 30, 26, 16))
    P = vf.p
    a0, a1 = P(-bp / 2, -hp / 2), P(bp / 2, hp / 2)
    sheet.rect(a0[0], a0[1], a1[0] - a0[0], a1[1] - a0[1], "S-PLATE")
    for s in (1, -1):  # beam outline behind the plate (hidden)
        f0, f1 = P(-bf / 2, s * d / 2), P(bf / 2, s * (d / 2 - tf))
        sheet.rect(f0[0], min(f0[1], f1[1]), f1[0] - f0[0], abs(f1[1] - f0[1]), "S-HIDDEN")
    w0, w1 = P(-tw / 2, -(d / 2 - tf)), P(tw / 2, d / 2 - tf)
    sheet.rect(w0[0], w0[1], w1[0] - w0[0], w1[1] - w0[1], "S-HIDDEN")
    for v in all_rows:
        for uu in (-g / 2, g / 2):
            _hole_mark(sheet, *P(uu, v), hole / 2 / vf.scale)
    sheet.line(*P(0, -hp / 2 - 20), *P(0, hp / 2 + 20), "S-CENTER")
    dim(sheet, P(-bp / 2, -hp / 2), P(bp / 2, -hp / 2), -7, bp, u)
    dim(sheet, P(-g / 2, hp / 2), P(g / 2, hp / 2), 6, g, u)
    dim(sheet, P(-bp / 2, -hp / 2), P(-bp / 2, hp / 2), 18, hp, u)
    outer = sorted({hp / 2, d / 2, *[v for v in rows_v if v > d / 2]}, reverse=True)
    for va, vb in itertools.pairwise(outer):
        dim(sheet, P(bp / 2, vb), P(bp / 2, va), -7, va - vb, u)
    inner = sorted({d / 2 - tf, *[v for v in rows_v if v < d / 2]}, reverse=True)
    for va, vb in itertools.pairwise(inner):
        dim(sheet, P(bp / 2, vb), P(bp / 2, va), -7, va - vb, u)
    dim(sheet, P(bp / 2, -d / 2), P(bp / 2, d / 2), -16, d, u)
    leader(sheet, P(g / 2, rows_v[0]), (a1[0] + 4, a1[1] + 6),
           _bolt_desc(2 * len(all_rows), inp.bolt, inp.bolt_group, inp.threads_excluded))  # fmt: skip
    view_title(sheet, left[0] + left[2] / 2, a0[1] - 20, "End plate elevation", vf.scale)
    # ---- side view: plate, beam stub and (when a column) the column flange
    col = inp.support == "column"
    tfc = inp.column_flange_thickness if col else 0.0
    dc = inp.column_depth if col else 0.0
    stub = 0.9 * d
    u_min = -(dc if col else tp + 10)
    vf2 = _fit(right, u_min, -hp / 2 - 60, tp + stub, hp / 2 + 60, (14, 30, 22, 14))
    Q = vf2.p
    p0, p1 = Q(0, -hp / 2), Q(tp, hp / 2)
    sheet.rect(p0[0], p0[1], p1[0] - p0[0], p1[1] - p0[1], "S-PLATE", True)
    for s in (1, -1):
        sheet.line(*Q(tp, s * d / 2), *Q(tp + stub, s * d / 2), "S-MEMBER")
        sheet.line(*Q(tp, s * (d / 2 - tf)), *Q(tp + stub, s * (d / 2 - tf)), "S-MEMBER")
    e0, e1 = Q(tp + stub, -d / 2), Q(tp + stub, d / 2)
    break_line(sheet, e0[0], e0[1], e1[0], e1[1])
    if inp.configuration in ("4ES", "8ES"):
        hst = ext
        lst = hst / math.tan(math.radians(30))
        for s in (1, -1):
            sheet.add(Polyline((Q(tp, s * d / 2), Q(tp, s * (d / 2 + hst)), Q(tp + lst, s * d / 2)),
                               "S-PLATE", True))  # fmt: skip
        leader(sheet, Q(tp + lst / 3, d / 2 + hst / 3), (Q(tp + stub, 0)[0] + 2, Q(0, hp / 2 + 40)[1]),
               f"STIFFENER t = {_n(inp.stiffener_thickness)} mm, {_mat(inp.stiffener_material)}")  # fmt: skip
    if col:
        c_top, c_bot = hp / 2 + 50, -hp / 2 - 50
        for uu in (-tfc, -dc + tfc):
            sheet.line(*Q(uu, c_bot), *Q(uu, c_top), "S-MEMBER")
        for uu in (0.0, -dc):
            sheet.line(*Q(uu, c_bot), *Q(uu, c_top), "S-MEMBER")
        for vv in (c_top, c_bot):
            q0, q1 = Q(-dc, vv), Q(0, vv)
            break_line(sheet, q0[0], q0[1], q1[0], q1[1])
        sheet.text(*Q(-dc / 2, c_top + 12), "COLUMN", 2.0, "S-ANNO", "middle")
    db = j.BOLT_SIZES[inp.bolt].d if inp.bolt in j.BOLT_SIZES else 20.0
    for v in all_rows:
        _bolt_side(sheet, Q(-tfc if col else 0, 0)[0], Q(tp, 0)[0], Q(0, v)[1], db / vf2.scale)
    dim(sheet, Q(0, hp / 2), Q(tp, hp / 2), 8, tp, u)
    flange = f"{_n(inp.flange_weld)}" if inp.flange_weld > 0 else ""
    weld_symbol(sheet, Q(tp, d / 2 - tf / 2), flange, both=True, cjp=inp.flange_weld <= 0,
                tail="CJP" if inp.flange_weld <= 0 else "BEAM FLANGES", up=False)  # fmt: skip
    weld_symbol(sheet, Q(tp, 0), f"{_n(inp.web_weld)}", both=True, tail="BEAM WEB", up=False)
    view_title(sheet, right[0] + right[2] / 2, Q(0, -hp / 2 - 60)[1] - 14, "Side view", vf2.scale)
    rows = [
        ["Configuration", f"{inp.configuration} (AISC Design Guide 4), support: {inp.support}"],
        ["End plate", f"{_n(bp)} x {_n(hp)} x {_n(tp)} mm, {_mat(inp.plate_material)}"],
        ["Beam", f"d = {_n(d)}, bf = {_n(bf)}, tf = {_n(tf)}, tw = {_n(tw)} mm, {_mat(inp.beam_material)}"],
        ["Bolts", _bolt_desc(2 * len(all_rows), inp.bolt, inp.bolt_group, inp.threads_excluded)],
        ["Welds", ("flanges CJP" if inp.flange_weld <= 0 else f"flanges {_n(inp.flange_weld)} mm fillet both faces")
                  + f", web {_n(inp.web_weld)} mm fillet both sides, FEXX = {inp.fexx:.0f} MPa"],
        ["Loads (" + inp.method + ")", f"moment {inp.moment / 1e6:,.1f} kN·m, shear {_kn(inp.shear)}"],
    ]  # fmt: skip
    _data_block(sheet, data, rows, res)
    notes = [
        (
            "Bolt rows are mirrored about the beam mid-depth, as assumed in the design "
            "(compression-side bolts resist shear, DG4)."
        ),
        (
            "Bolt pretension, column continuity plates and stiffener welds: BY ENGINEER "
            "unless reported as checked in the design."
        ),
    ]
    mats = [f"End plate: {_mat(inp.plate_material)}", f"Beam: {_mat(inp.beam_material)}",
            f"Bolts: AISC 360-22 Group {inp.bolt_group}"]  # fmt: skip
    return _finish(ctx, sheet, notes, mats, res)


# ------------------------------------------------------------------ CD-03 shear tab


def shear_tab_detail(ctx: Context, inp: ShearTabInput, res: ConnectionResult) -> Sheet:
    sheet = Sheet("CD-03", "Typical single-plate shear connection detail")
    left, right, data = _views(sheet, 0.5)
    u = ctx.units
    a, ep, ev, s, n = inp.weld_to_bolts, inp.edge_plate, inp.edge_vertical, inp.pitch, inp.bolts
    W, H = a + ep, 2 * ev + (n - 1) * s
    ts, tp = inp.support_thickness, inp.plate_thickness
    hole = _hole(inp.bolt)
    beam_end = a - inp.edge_beam
    # ---- elevation (u from the support face, v up from the plate bottom)
    vf = _fit(left, -ts - 10, -40, W + 80, H + 40, (24, 30, 24, 16))
    P = vf.p
    s0, s1 = P(-ts, -40), P(0, H + 40)
    sheet.rect(s0[0], s0[1], s1[0] - s0[0], s1[1] - s0[1], "S-MEMBER")
    p0, p1 = P(0, 0), P(W, H)
    sheet.rect(p0[0], p0[1], p1[0] - p0[0], p1[1] - p0[1], "S-PLATE")
    sheet.line(*P(beam_end, -30), *P(beam_end, H + 30), "S-HIDDEN")
    sheet.text(*P(W + 20, H + 22), f"BEAM WEB tw = {_n(inp.beam_web)}", 1.8, "S-ANNO")
    vs = [H - ev - i * s for i in range(n)]
    for v in vs:
        _hole_mark(sheet, *P(a, v), hole / 2 / vf.scale)
    chain = [H, *vs, 0.0]
    for va, vb in itertools.pairwise(chain):
        dim(sheet, P(W, vb), P(W, va), -7, va - vb, u)
    dim(sheet, P(0, 0), P(0, H), 12, H, u)
    dim(sheet, P(0, H), P(a, H), 7, a, u)
    dim(sheet, P(a, H), P(W, H), 7, ep, u)
    dim(sheet, P(beam_end, 0), P(a, 0), -8, inp.edge_beam, u)
    weld_symbol(sheet, P(0, H * 0.75), f"{_n(inp.weld)}", both=True, left=True)
    leader(sheet, P(a, vs[-1]), (p1[0] + 6, p0[1] - 8),
           _bolt_desc(n, inp.bolt, inp.bolt_group, inp.threads_excluded))  # fmt: skip
    view_title(sheet, left[0] + left[2] / 2, P(0, -40)[1] - 14, "Elevation", vf.scale)
    # ---- plan section (u from the support face, v across thickness)
    vf2 = _fit(right, -ts - 10, -inp.beam_web - 40, W + 60, tp + 40, (14, 30, 20, 16))
    Q = vf2.p
    s0, s1 = Q(-ts, -inp.beam_web - 30), Q(0, tp + 30)
    sheet.rect(s0[0], s0[1], s1[0] - s0[0], s1[1] - s0[1], "S-MEMBER")
    q0, q1 = Q(0, 0), Q(W, tp)
    sheet.rect(q0[0], q0[1], q1[0] - q0[0], q1[1] - q0[1], "S-PLATE", True)
    w0, w1 = Q(beam_end, -inp.beam_web), Q(W + 50, 0)
    sheet.rect(w0[0], w0[1], w1[0] - w0[0], w1[1] - w0[1], "S-MEMBER")
    break_line(sheet, w1[0], w0[1] - 2, w1[0], w1[1] + 2)
    for side, sgn in ((tp, 1), (0.0, -1)):
        wz = inp.weld / vf2.scale
        bx, by = Q(0, side)
        sheet.add(Polyline(((bx, by), (bx + wz, by), (bx, by + sgn * wz)), "S-WELD", True, True))
    db = j.BOLT_SIZES[inp.bolt].d if inp.bolt in j.BOLT_SIZES else 20.0
    bx = Q(a, 0)[0]
    sheet.add(Polyline((Q(a, -inp.beam_web - 25), Q(a, tp + 25)), "S-CENTER"))
    _bolt_side_v(sheet, bx, Q(0, -inp.beam_web)[1], Q(0, tp)[1], db / vf2.scale)
    dim(sheet, Q(W, 0), Q(W, tp), -6, tp, u)
    view_title(
        sheet, right[0] + right[2] / 2, Q(0, -inp.beam_web - 40)[1] - 14, "Plan section", vf2.scale
    )
    rows = [
        ["Plate", f"{_n(W)} x {_n(H)} x {_n(tp)} mm, {_mat(inp.plate_material)}"],
        ["Bolts", _bolt_desc(n, inp.bolt, inp.bolt_group, inp.threads_excluded)],
        ["Weld", f"{_n(inp.weld)} mm fillet both sides, FEXX = {inp.fexx:.0f} MPa"],
        ["Beam / support", (f"web tw = {_n(inp.beam_web)} mm ({_mat(inp.beam_material)}), "
                           f"support t = {_n(ts)} mm")],
        ["Load (" + inp.method + ")", f"shear {_kn(inp.shear)}"],
    ]  # fmt: skip
    _data_block(sheet, data, rows, res)
    mats = [f"Plate: {_mat(inp.plate_material)}", f"Bolts: AISC 360-22 Group {inp.bolt_group}"]
    return _finish(ctx, sheet, ["Beam depth and cope (if any): see the GA drawings."], mats, res)


def _bolt_side_v(sheet: Sheet, x: float, y0: float, y1: float, d: float) -> None:
    h = max(d * 0.85, 0.6)
    sheet.line(x - d / 2, y0, x - d / 2, y1, "S-BOLT")
    sheet.line(x + d / 2, y0, x + d / 2, y1, "S-BOLT")
    sheet.rect(x - h, y1, 2 * h, h * 0.7, "S-BOLT")
    sheet.rect(x - h, y0 - h * 0.7, 2 * h, h * 0.7, "S-BOLT")


# ------------------------------------------------------------------ CD-04 gusset


def gusset_detail(ctx: Context, inp: GussetInput, res: ConnectionResult) -> Sheet:
    sheet = Sheet("CD-04", "Typical bracing gusset detail")
    left, right, data = _views(sheet, 0.55)
    u = ctx.units
    g, s, nl, nb = inp.gauge, inp.pitch, inp.lines, inp.bolts_per_line
    group_w = (nl - 1) * g
    W = inp.gusset_width or (group_w + 2 * inp.edge_side)
    W = max(W, inp.weld_length)
    H = inp.unbraced_length + (nb - 1) * s + inp.edge_end
    tg, tb, ts = inp.gusset_thickness, inp.brace_thickness, inp.support_thickness
    hole = _hole(inp.bolt)
    # ---- elevation: force vertical, support (weld) along the bottom
    vf = _fit(left, -W / 2 - 40, -ts - 10, W / 2 + 40, H + 120, (24, 30, 30, 16))
    P = vf.p
    sp0, sp1 = P(-W / 2 - 40, -ts), P(W / 2 + 40, 0)
    sheet.rect(sp0[0], sp0[1], sp1[0] - sp0[0], sp1[1] - sp0[1], "S-MEMBER")
    p0, p1 = P(-W / 2, 0), P(W / 2, H)
    sheet.rect(p0[0], p0[1], p1[0] - p0[0], p1[1] - p0[1], "S-PLATE")
    us = [(i - (nl - 1) / 2) * g for i in range(nl)]
    vs = [H - inp.edge_end - i * s for i in range(nb)]
    for uu in us:
        for v in vs:
            _hole_mark(sheet, *P(uu, v), hole / 2 / vf.scale)
    bw = group_w + 2 * inp.edge_side
    b0 = vs[-1] - inp.brace_edge_end
    sheet.add(Polyline((P(-bw / 2, H + 110), P(-bw / 2, b0), P(bw / 2, b0), P(bw / 2, H + 110)),
                       "S-HIDDEN"))  # fmt: skip
    sheet.text(*P(0, H + 90), "BRACE", 2.0, "S-ANNO", "middle")
    sheet.line(*P(0, -ts - 10), *P(0, H + 115), "S-CENTER")
    chain = [H, *vs, 0.0]
    for va, vb in itertools.pairwise(chain):
        dim(sheet, P(W / 2, vb), P(W / 2, va), -7, va - vb, u)
    dim(sheet, P(-W / 2, 0), P(-W / 2, H), 9, H, u)
    if nl > 1:
        dim(sheet, P(us[0], H), P(us[-1], H), 7, group_w, u)
    dim(sheet, P(-W / 2, 0), P(W / 2, 0), -ts / vf.scale - 8, W, u)
    weld_symbol(sheet, P(W / 4, 0), f"{_n(inp.weld)}", both=True,
                tail=f"L = {fmt_length(inp.weld_length, u)}", up=False)  # fmt: skip
    leader(sheet, P(us[-1], vs[0]), (p1[0] + 8, p1[1] + 14),
           _bolt_desc(nl * nb, inp.bolt, inp.bolt_group, inp.threads_excluded))  # fmt: skip
    view_title(sheet, left[0] + left[2] / 2, sp0[1] - 20, "Gusset elevation", vf.scale)
    # ---- section across the plate (u across thickness, v along the force)
    vf2 = _fit(right, -tg - tb - 40, -ts - 10, tg + 40, H + 60, (16, 30, 20, 16))
    Q = vf2.p
    c0, c1 = Q(-tg - tb - 40, -ts), Q(tg + 40, 0)
    sheet.rect(c0[0], c0[1], c1[0] - c0[0], c1[1] - c0[1], "S-MEMBER")
    q0, q1 = Q(0, 0), Q(tg, H)
    sheet.rect(q0[0], q0[1], q1[0] - q0[0], q1[1] - q0[1], "S-PLATE", True)
    r0, r1 = Q(-tb, b0), Q(0, H + 55)
    sheet.rect(r0[0], r0[1], r1[0] - r0[0], r1[1] - r0[1], "S-MEMBER")
    db = j.BOLT_SIZES[inp.bolt].d if inp.bolt in j.BOLT_SIZES else 20.0
    for v in vs:
        _bolt_side(sheet, Q(-tb, 0)[0], Q(tg, 0)[0], Q(0, v)[1], db / vf2.scale)
    wz = inp.weld / vf2.scale
    for x_, sgn in ((Q(0, 0)[0], -1), (Q(tg, 0)[0], 1)):
        sheet.add(
            Polyline(((x_, q0[1]), (x_ + sgn * wz, q0[1]), (x_, q0[1] + wz)), "S-WELD", True, True)
        )
    dim(sheet, Q(0, H), Q(tg, H), 6, tg, u)
    view_title(sheet, right[0] + right[2] / 2, c0[1] - 16, "Section", vf2.scale)
    rows = [
        ["Gusset", f"t = {_n(tg)} mm, {_mat(inp.gusset_material)}; outline {_n(W)} x {_n(H)} mm (schematic)"],
        ["Bolts", _bolt_desc(nl * nb, inp.bolt, inp.bolt_group, inp.threads_excluded)
                  + (", slip-critical class " + inp.surface if inp.slip_critical else "")],
        ["Weld to support", f"{_n(inp.weld)} mm fillet both sides, L = {_n(inp.weld_length)} mm each side"],
        ["Brace", f"connected element t = {_n(tb)} mm, {_mat(inp.brace_material)}"],
        ["Loads (" + inp.method + ")", f"tension {_kn(inp.tension)}, compression {_kn(inp.compression)}"],
    ]  # fmt: skip
    _data_block(sheet, data, rows, res)
    notes = [
        (
            "Gusset outline is schematic: width from the bolt group (or the design width) and "
            "height from the unbraced length L used in the J4.4 check. Final shape, clips and "
            "work-point geometry BY ENGINEER / detailer."
        ),
        (
            f"Weld axis at {_n(inp.weld_angle)}° to the brace force in the design; drawn "
            "perpendicular for clarity."
        ),
    ]
    mats = [f"Gusset: {_mat(inp.gusset_material)}", f"Bolts: AISC 360-22 Group {inp.bolt_group}"]
    return _finish(ctx, sheet, notes, mats, res)


# ------------------------------------------------------------------ registry


def app_inputs(block: dict[str, Any], method: str) -> dict[str, Any]:
    """Saved connection inputs as the app stores them (no method, the end
    plate support as a `splice` toggle, gusset shear planes as text) mapped to
    the design input fields, as the app does before a design request."""
    out = dict(block)
    if "splice" in out:
        out["support"] = "splice" if out.pop("splice") else "column"
    if "shear_planes" in out:
        out["shear_planes"] = int(out["shear_planes"])
    out.setdefault("method", method)
    return out


@dataclass(frozen=True)
class Detail:
    number: str
    title: str
    key: str
    model: type[Any]
    design: Callable[[Any], ConnectionResult]
    draw: Callable[[Context, Any, ConnectionResult], Sheet]

    def _load(self, ctx: Context) -> tuple[Any, ConnectionResult] | str:
        block = saved(ctx.doc, "connections", self.key)
        if block is None:
            return "No saved design for this connection (Connections screen > Save)."
        try:
            inp = self.model.model_validate(app_inputs(block, ctx.doc.codes.method.value))
            return inp, self.design(inp)
        except (ValidationError, ConnectionError, ValueError) as exc:
            return f"The saved design inputs are not valid: {str(exc).splitlines()[0]}"

    def check(self, ctx: Context) -> str:
        r = self._load(ctx)
        return r if isinstance(r, str) else ""

    def build(self, ctx: Context) -> Sheet:
        r = self._load(ctx)
        if isinstance(r, str):
            raise ValueError(r)  # noqa: TRY004
        return self.draw(ctx, *r)


DETAILS: tuple[Detail, ...] = (
    Detail("CD-01", "Typical column base plate detail", "base_plate", BasePlateInput,
           design_base_plate, base_plate_detail),
    Detail("CD-02", "Typical moment end plate detail", "end_plate", EndPlateInput,
           design_end_plate, end_plate_detail),
    Detail("CD-03", "Typical single-plate shear connection detail", "shear_tab", ShearTabInput,
           design_shear_tab, shear_tab_detail),
    Detail("CD-04", "Typical bracing gusset detail", "gusset", GussetInput,
           design_gusset, gusset_detail),
)  # fmt: skip
