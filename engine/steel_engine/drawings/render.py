"""Exports of a :class:`Sheet`: SVG, PDF (vector), DXF (paper millimetres,
one layer per drawing layer) and PNG (raster of the PDF)."""

from __future__ import annotations

import io
import math
from typing import Any
from xml.sax.saxutils import escape

from steel_engine.drawings.core import (
    DASHES,
    LAYERS,
    Circle,
    Entity,
    Line,
    Polyline,
    Sheet,
    Text,
)

PT_PER_MM = 72 / 25.4

_PDF_REPLACE = {"−": "-", "λ": "lambda", "φ": "phi", "Ω": "Omega", "≤": "<=", "≥": ">=", "·": "."}


def _rgb(c: tuple[int, int, int]) -> str:
    return f"#{c[0]:02x}{c[1]:02x}{c[2]:02x}"


# ------------------------------------------------------------------ SVG


def to_svg(sheet: Sheet) -> str:
    h = sheet.height
    out = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{sheet.width}mm" height="{h}mm" '
            f'viewBox="0 0 {sheet.width} {h}" font-family="Helvetica, Arial, sans-serif">'
        ),
        f"<title>{escape(sheet.number)} {escape(sheet.title)}</title>",
        f'<rect x="0" y="0" width="{sheet.width}" height="{h}" fill="#ffffff"/>',
    ]
    groups: dict[str, list[str]] = {}
    for e in sheet.entities:
        lay = LAYERS[e.layer]
        col = _rgb(lay.color)
        dash = DASHES[lay.linetype]
        da = f' stroke-dasharray="{" ".join(f"{d:g}" for d in dash)}"' if dash else ""
        stroke = f'stroke="{col}" stroke-width="{lay.weight}"{da} stroke-linecap="round"'
        g = groups.setdefault(e.layer, [])
        if isinstance(e, Line):
            g.append(
                f'<line x1="{e.x1:.3f}" y1="{h - e.y1:.3f}" x2="{e.x2:.3f}" '
                f'y2="{h - e.y2:.3f}" {stroke}/>'
            )
        elif isinstance(e, Polyline):
            pts = " ".join(f"{x:.3f},{h - y:.3f}" for x, y in e.points)
            tag = "polygon" if e.closed else "polyline"
            fill = col if e.fill else "none"
            g.append(f'<{tag} points="{pts}" fill="{fill}" {stroke} stroke-linejoin="round"/>')
        elif isinstance(e, Circle):
            fill = col if e.fill else "none"
            g.append(
                f'<circle cx="{e.cx:.3f}" cy="{h - e.cy:.3f}" r="{e.r:.3f}" fill="{fill}" {stroke}/>'
            )
        else:
            weight = ' font-weight="bold"' if e.bold else ""
            rot = (
                f' transform="rotate({-e.rotation:.3f} {e.x:.3f} {h - e.y:.3f})"'
                if e.rotation
                else ""
            )
            g.append(
                f'<text x="{e.x:.3f}" y="{h - e.y:.3f}" font-size="{e.height * 1.4:.3f}" '
                f'text-anchor="{e.anchor}" fill="{col}"{weight}{rot}>{escape(e.text)}</text>'
            )
    for name, items in groups.items():
        out.append(f'<g id="{name}">')
        out += items
        out.append("</g>")
    out.append("</svg>")
    return "\n".join(out)


# ------------------------------------------------------------------ PDF


def _pdf_text(s: str) -> str:
    for a, b in _PDF_REPLACE.items():
        s = s.replace(a, b)
    return s.encode("latin-1", "replace").decode("latin-1")


def draw_entities(c: Any, entities: list[Entity]) -> None:
    """Draws entities on a reportlab canvas whose user unit is the paper mm
    (also used by the report figures)."""
    c.setLineCap(1)
    c.setLineJoin(1)
    for e in entities:
        lay = LAYERS[e.layer]
        r, g, b = (v / 255 for v in lay.color)
        c.setStrokeColorRGB(r, g, b)
        c.setFillColorRGB(r, g, b)
        c.setLineWidth(lay.weight)
        c.setDash(list(DASHES[lay.linetype]) or [], 0)
        if isinstance(e, Line):
            c.line(e.x1, e.y1, e.x2, e.y2)
        elif isinstance(e, Polyline):
            p = c.beginPath()
            p.moveTo(*e.points[0])
            for pt in e.points[1:]:
                p.lineTo(*pt)
            if e.closed:
                p.close()
            c.drawPath(p, stroke=1, fill=1 if e.fill else 0)
        elif isinstance(e, Circle):
            c.circle(e.cx, e.cy, e.r, stroke=1, fill=1 if e.fill else 0)
        elif isinstance(e, Text):
            c.setDash([], 0)
            font = "Helvetica-Bold" if e.bold else "Helvetica"
            c.setFont(font, e.height * 1.4)
            c.saveState()
            c.translate(e.x, e.y)
            if e.rotation:
                c.rotate(e.rotation)
            s = _pdf_text(e.text)
            if e.anchor == "middle":
                c.drawCentredString(0, 0, s)
            elif e.anchor == "end":
                c.drawRightString(0, 0, s)
            else:
                c.drawString(0, 0, s)
            c.restoreState()


def to_pdf(sheets: list[Sheet]) -> bytes:
    """Vector PDF, one page per sheet. Text height = cap height × 1.4 font size."""
    from reportlab.pdfgen.canvas import Canvas  # type: ignore[import-untyped]

    buf = io.BytesIO()
    c = Canvas(buf, pagesize=(sheets[0].width * PT_PER_MM, sheets[0].height * PT_PER_MM))
    c.setTitle(", ".join(f"{s.number} {s.title}" for s in sheets))
    c.setCreator("Steel Design Pro")
    for sheet in sheets:
        c.setPageSize((sheet.width * PT_PER_MM, sheet.height * PT_PER_MM))
        c.scale(PT_PER_MM, PT_PER_MM)
        draw_entities(c, sheet.entities)
        c.showPage()
    c.save()
    return buf.getvalue()


def to_png(sheet: Sheet, dpi: int = 200) -> bytes:
    import pypdfium2 as pdfium  # type: ignore[import-untyped]

    pdf = pdfium.PdfDocument(to_pdf([sheet]))
    try:
        image = pdf[0].render(scale=dpi / 72).to_pil()
        out = io.BytesIO()
        image.save(out, format="PNG", optimize=True)
        return out.getvalue()
    finally:
        pdf.close()


# ------------------------------------------------------------------ DXF

_LT = {"continuous": "CONTINUOUS", "dashed": "DASHED", "center": "CENTER", "phantom": "PHANTOM"}


def to_dxf(sheet: Sheet) -> bytes:
    """DXF R2010 in paper millimetres (the sheet at its drawing scales)."""
    import ezdxf
    from ezdxf import units
    from ezdxf.enums import TextEntityAlignment

    doc = ezdxf.new("R2010", setup=True, units=units.MM)
    doc.header["$MEASUREMENT"] = 1
    doc.header["$LTSCALE"] = 1.0
    doc.header["$LWDISPLAY"] = 1
    doc.styles.add("SDP", font="arial.ttf")
    for name in sheet.layers_used():
        lay = LAYERS[name]
        layer = doc.layers.add(name, color=lay.aci, linetype=_LT[lay.linetype])
        layer.dxf.lineweight = round(lay.weight * 100)
    msp = doc.modelspace()
    align = {
        "start": TextEntityAlignment.BOTTOM_LEFT,
        "middle": TextEntityAlignment.BOTTOM_CENTER,
        "end": TextEntityAlignment.BOTTOM_RIGHT,
    }
    for e in sheet.entities:
        attrs = {"layer": e.layer}
        if isinstance(e, Line):
            msp.add_line((e.x1, e.y1), (e.x2, e.y2), dxfattribs=attrs)
        elif isinstance(e, Polyline):
            if e.fill:
                hatch = msp.add_hatch(dxfattribs=attrs)
                hatch.paths.add_polyline_path(list(e.points), is_closed=True)
            msp.add_lwpolyline(list(e.points), close=e.closed, dxfattribs=attrs)
        elif isinstance(e, Circle):
            if e.fill:
                hatch = msp.add_hatch(dxfattribs=attrs)
                path = hatch.paths.add_edge_path()
                path.add_arc((e.cx, e.cy), e.r, 0, 360)
            msp.add_circle((e.cx, e.cy), e.r, dxfattribs=attrs)
        elif isinstance(e, Text):
            t = msp.add_text(
                e.text,
                height=e.height,
                rotation=e.rotation,
                dxfattribs={**attrs, "style": "SDP"},
            )
            t.set_placement((e.x, e.y), align=align[e.anchor])
    stream = io.StringIO()
    doc.write(stream)
    return stream.getvalue().encode("utf-8")


def bounds(sheet: Sheet) -> tuple[float, float, float, float]:
    xs: list[float] = []
    ys: list[float] = []
    for e in sheet.entities:
        if isinstance(e, Line):
            xs += [e.x1, e.x2]
            ys += [e.y1, e.y2]
        elif isinstance(e, Polyline):
            xs += [p[0] for p in e.points]
            ys += [p[1] for p in e.points]
        elif isinstance(e, Circle):
            xs += [e.cx - e.r, e.cx + e.r]
            ys += [e.cy - e.r, e.cy + e.r]
        else:
            xs.append(e.x)
            ys.append(e.y)
    if not xs:
        return (0.0, 0.0, 0.0, 0.0)
    return (min(xs), min(ys), max(xs), max(ys))


__all__ = ["bounds", "math", "to_dxf", "to_pdf", "to_png", "to_svg"]
