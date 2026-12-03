"""Sheet layout: border, title block, notes, view titles, dimensions, grid
bubbles and tables. The title block is an original design for this program.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from steel_engine.drawings.core import Sheet, fmt_length, text_width

MARGIN = 10.0
TITLE_W = 180.0
TITLE_H = 52.0
NOTES_W = 110.0

STATUS_NOTE = (
    "Generated from the Steel Design Pro model. For review only: not for construction "
    "until checked and approved by the engineer of record."
)


@dataclass(frozen=True)
class TitleData:
    project: str
    client: str
    location: str
    engineer: str
    revision: str
    date: str
    units: str  # "SI" or "US"


def drawing_area(sheet: Sheet, notes: bool = True) -> tuple[float, float, float, float]:
    """Paper box free for views (x, y, w, h): inside the border, above the
    title block and left of the notes column when present."""
    x0, y0 = MARGIN + 10, MARGIN  # 20 mm binding margin on the left
    right = sheet.width - MARGIN - (NOTES_W if notes else 0.0)
    return x0 + 2, y0 + TITLE_H + 2, right - x0 - 4, sheet.height - MARGIN - y0 - TITLE_H - 4


def frame(sheet: Sheet, data: TitleData, notes: list[str], materials: list[str]) -> None:
    w, h = sheet.width, sheet.height
    x0, y0 = MARGIN + 10, MARGIN
    sheet.rect(x0, y0, w - x0 - MARGIN, h - y0 - MARGIN, "S-BORDER")
    # zone ticks on the border (every 50 mm) for referencing
    for i, x in enumerate(range(int(x0) + 50, int(w - MARGIN), 50)):
        sheet.line(x, h - MARGIN, x, h - MARGIN + 3, "S-TITLE")
        sheet.text(x - 25, h - MARGIN + 0.8, str(i + 1), 1.8, "S-TITLE-TEXT", "middle")
    _title_block(sheet, data)
    _notes(sheet, notes, materials, data.units)


def _title_block(sheet: Sheet, d: TitleData) -> None:
    x = sheet.width - MARGIN - TITLE_W
    y = MARGIN
    sheet.rect(x, y, TITLE_W, TITLE_H, "S-TITLE")
    # rows from the top
    rows = [14.0, 10.0, 14.0, 14.0]
    ys = [y + TITLE_H]
    for r in rows:
        ys.append(ys[-1] - r)
    for yy in ys[1:-1]:
        sheet.line(x, yy, x + TITLE_W, yy, "S-TITLE")

    def cell(cx: float, cy_top: float, cw: float, label: str, value: str, vh: float = 3.0) -> None:
        sheet.text(cx + 1.5, cy_top - 3.0, label.upper(), 1.6, "S-TITLE-TEXT")
        txt = value
        while text_width(txt, vh) > cw - 3 and len(txt) > 4:
            txt = txt[:-2]
        if txt != value:
            txt = txt[:-1] + "…"
        sheet.text(cx + 1.5, cy_top - 3.6 - vh, txt, vh, "S-TITLE-TEXT", bold=vh >= 3.5)

    # row 1: program mark and project
    sheet.line(x + 56, ys[0], x + 56, ys[1], "S-TITLE")
    sheet.text(x + 3, ys[0] - 7.0, "STEEL DESIGN PRO", 3.4, "S-TITLE-TEXT", bold=True)
    sheet.text(x + 3, ys[0] - 11.5, "Structural steel design", 1.9, "S-TITLE-TEXT")
    cell(x + 56, ys[0], TITLE_W - 56, "Project", d.project, 3.5)
    # row 2: client, location
    sheet.line(x + 90, ys[1], x + 90, ys[2], "S-TITLE")
    cell(x, ys[1], 90, "Client", d.client or "-", 2.5)
    cell(x + 90, ys[1], 90, "Location", d.location or "-", 2.5)
    # row 3: drawing title
    cell(x, ys[2], TITLE_W, "Drawing title", sheet.title.upper(), 3.5)
    # row 4: number, rev, scale, date, units, engineer
    cols: list[tuple[str, str, float]] = [
        ("Drawing no.", sheet.number, 34),
        ("Rev", d.revision, 14),
    ]
    cols += [("Scale", " / ".join(sheet.scales) or "NTS", 36), ("Date", d.date, 26)]
    cols += [("Units", "mm" if d.units != "US" else "ft-in", 18)]
    cols += [("Engineer", d.engineer or "-", TITLE_W - 128)]
    cx = x
    for label, value, cw in cols:
        cell(cx, ys[3], cw, label, value, 3.0)
        cx += cw
        if cx < x + TITLE_W - 0.1:
            sheet.line(cx, ys[3], cx, ys[4], "S-TITLE")


def _notes(sheet: Sheet, notes: list[str], materials: list[str], units: str) -> None:
    x = sheet.width - MARGIN - NOTES_W
    top = sheet.height - MARGIN
    bottom = MARGIN + TITLE_H
    sheet.line(x, bottom, x, top, "S-TITLE")
    y = top - 6
    lines: list[tuple[str, float, bool]] = [("GENERAL NOTES", 2.8, True)]
    all_notes = [
        "All dimensions in millimetres unless noted."
        if units != "US"
        else "All dimensions in feet and inches unless noted.",
        "Do not scale from this drawing.",
        *notes,
        STATUS_NOTE,
    ]
    for i, n in enumerate(all_notes, 1):
        lines += [(s, 2.0, False) for s in _wrap(f"{i}. {n}", NOTES_W - 8, 2.0)]
    lines.append(("", 2.0, False))
    lines.append(("MATERIALS", 2.8, True))
    for m in materials:
        lines += [(s, 2.0, False) for s in _wrap(f"- {m}", NOTES_W - 8, 2.0)]
    for s, hh, bold in lines:
        if y < bottom + 4:
            sheet.text(x + 3, y, "(continued in the report)", 2.0, "S-TITLE-TEXT")
            break
        if s:
            sheet.text(x + 3, y, s, hh, "S-TITLE-TEXT", bold=bold)
        y -= hh * 1.55


def _wrap(s: str, width: float, h: float) -> list[str]:
    words, out, cur = s.split(), [], ""
    for wd in words:
        trial = f"{cur} {wd}".strip()
        if text_width(trial, h) > width and cur:
            out.append(cur)
            cur = "   " + wd
        else:
            cur = trial
    if cur:
        out.append(cur)
    return out


def view_title(sheet: Sheet, x: float, y: float, title: str, scale: int | None) -> None:
    """Underlined view title centred at (x, y) with its scale."""
    sheet.text(x, y, title.upper(), 3.2, "S-ANNO", "middle", bold=True)
    w = text_width(title, 3.2)
    sheet.line(x - w / 2, y - 1.2, x + w / 2, y - 1.2, "S-ANNO")
    sheet.line(x - w / 2, y - 1.9, x + w / 2, y - 1.9, "S-ANNO")
    if scale:
        sheet.text(x, y - 5.5, f"SCALE 1:{scale}", 2.2, "S-ANNO", "middle")
        label = f"1:{scale}"
        if label not in sheet.scales:
            sheet.scales.append(label)


def dim(
    sheet: Sheet,
    p1: tuple[float, float],
    p2: tuple[float, float],
    offset: float,
    value_mm: float,
    units: str,
    text_h: float = 2.2,
) -> None:
    """Aligned dimension between paper points p1, p2; the dimension line is
    offset to the left of p1→p2 by `offset` mm (negative = right). Oblique
    ticks, extension lines with 1 mm gap and 2 mm overshoot."""
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    length = math.hypot(dx, dy)
    if length < 1e-6:
        return
    ux, uy = dx / length, dy / length
    nx, ny = -uy, ux
    s = 1.0 if offset >= 0 else -1.0
    a = (p1[0] + nx * offset, p1[1] + ny * offset)
    b = (p2[0] + nx * offset, p2[1] + ny * offset)
    for p, q in ((p1, a), (p2, b)):
        sheet.line(
            p[0] + nx * s * 1.0, p[1] + ny * s * 1.0, q[0] + nx * s * 2.0, q[1] + ny * s * 2.0,
            "S-DIM",
        )  # fmt: skip
    sheet.line(a[0] - ux * 1.5, a[1] - uy * 1.5, b[0] + ux * 1.5, b[1] + uy * 1.5, "S-DIM")
    t = 1.2
    for c in (a, b):
        sheet.line(
            c[0] - (ux + nx) * t, c[1] - (uy + ny) * t, c[0] + (ux + nx) * t, c[1] + (uy + ny) * t,
            "S-DIM",
        )  # fmt: skip
    ang = math.degrees(math.atan2(dy, dx))
    if ang > 90.01 or ang <= -89.99:
        ang -= 180 if ang > 0 else -180
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    rad = math.radians(ang)
    tx, ty = mx - math.sin(rad) * 0.8, my + math.cos(rad) * 0.8
    sheet.text(tx, ty, fmt_length(value_mm, units), text_h, "S-DIM", "middle", ang)


def grid_bubble(sheet: Sheet, x: float, y: float, label: str, r: float = 4.0) -> None:
    from steel_engine.drawings.core import Circle

    sheet.add(Circle(x, y, r, "S-GRID-TEXT"))
    sheet.text(x, y - 1.2, label, 3.0, "S-GRID-TEXT", "middle", bold=True)


def table(
    sheet: Sheet,
    x: float,
    y_top: float,
    headers: list[str],
    widths: list[float],
    rows: list[list[str]],
    row_h: float = 6.0,
    text_h: float = 2.3,
) -> float:
    """Ruled table; returns the y of its bottom edge."""
    total = sum(widths)
    n = len(rows) + 1
    sheet.rect(x, y_top - n * row_h, total, n * row_h, "S-TABLE")
    sheet.rect(x, y_top - row_h, total, row_h, "S-TABLE")
    for i in range(2, n):
        sheet.line(x, y_top - i * row_h, x + total, y_top - i * row_h, "S-TABLE")
    cx = x
    for w in widths[:-1]:
        cx += w
        sheet.line(cx, y_top, cx, y_top - n * row_h, "S-TABLE")
    for r, cells in enumerate([headers, *rows]):
        cx = x
        for w, c in zip(widths, cells, strict=False):
            txt = c
            while text_width(txt, text_h) > w - 2 and len(txt) > 3:
                txt = txt[:-1]
            sheet.text(cx + 1.2, y_top - r * row_h - row_h / 2 - text_h / 2.6, txt, text_h,
                       "S-TABLE", bold=r == 0)  # fmt: skip
            cx += w
    return y_top - n * row_h
