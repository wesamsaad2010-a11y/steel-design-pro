"""The structural calculation report as a PDF (reportlab platypus).

A4 portrait body pages with a header, a footer and "page X of N"; optional
A3 landscape pages with the drawing sheets. Sections, tables and figures are
numbered and the contents page is built from the headings. Every result
printed names its load case or combination and its member, connection or
purlin, and the code clause the engine reports for it.
"""

from __future__ import annotations

import io
import math
import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

from steel_engine.analysis.run import AnalysisResults, ResultSet
from steel_engine.drawings.catalogue import build as build_drawing
from steel_engine.drawings.context import ROLE_NAME, section_label
from steel_engine.drawings.core import Sheet
from steel_engine.drawings.render import PT_PER_MM, draw_entities
from steel_engine.model.loads import LoadType
from steel_engine.reports.compute import ReportData, compute
from steel_engine.reports.figures import (
    COMPONENTS,
    deflected_figure,
    diagram_figure,
    geometry_figure,
    governing_plane,
    max_component,
    plane_members,
)
from steel_engine.reports.units import Kind, Units, num, ratio

REPORT_TITLE = "Structural Calculation Report"
NOT_APPROVED = (
    "This report was produced by a computer program. It has not been checked, "
    "approved or stamped by an engineer. All results must be reviewed by the "
    "engineer of record before any use for construction."
)

# ------------------------------------------------------------------ options


@dataclass(frozen=True)
class ReportOptions:
    include_drawings: bool = True
    date: str | None = None


# ------------------------------------------------------------------ fonts and text

_FONT_CANDIDATES = (
    ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
    ("C:/Windows/Fonts/tahoma.ttf", "C:/Windows/Fonts/tahomabd.ttf"),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ("/usr/share/fonts/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"),
    ("/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
     "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"),
    ("/System/Library/Fonts/Supplemental/Arial.ttf",
     "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
)  # fmt: skip

_fonts: tuple[str, str] | None = None


def fonts() -> tuple[str, str]:
    """(regular, bold): a Unicode TrueType font of the system when one is
    found (Arabic project names, ≤, φ ...), else the PDF base font."""
    global _fonts
    if _fonts is not None:
        return _fonts
    from reportlab.lib.fonts import addMapping  # type: ignore[import-untyped]
    from reportlab.pdfbase import pdfmetrics  # type: ignore[import-untyped]
    from reportlab.pdfbase.ttfonts import TTFont  # type: ignore[import-untyped]

    _fonts = ("Helvetica", "Helvetica-Bold")
    for reg, bold in _FONT_CANDIDATES:
        if Path(reg).is_file() and Path(bold).is_file():
            try:
                pdfmetrics.registerFont(TTFont("SDP", reg))
                pdfmetrics.registerFont(TTFont("SDP-Bold", bold))
            except Exception:  # noqa: BLE001, S112 - a broken font file: try the next one
                continue
            addMapping("SDP", 0, 0, "SDP")
            addMapping("SDP", 1, 0, "SDP-Bold")
            addMapping("SDP", 0, 1, "SDP")
            addMapping("SDP", 1, 1, "SDP-Bold")
            _fonts = ("SDP", "SDP-Bold")
            break
    return _fonts


_ARABIC = re.compile(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]")
_LATIN1_REPLACE = {"−": "-", "λ": "lambda", "φ": "phi", "Ω": "Omega", "≤": "<=", "≥": ">=",
                   "·": ".", "√": "sqrt", "α": "alpha", "ψ": "psi", "×": "x", "∞": "inf",
                   "τ": "tau", "Δ": "Delta", "δ": "delta", "°": " deg"}  # fmt: skip


def shape(s: str) -> str:
    """Arabic text in visual order with joined letter forms (the PDF font
    has no shaping engine). Without a Unicode font, characters outside
    Latin-1 are spelled out or replaced."""
    if fonts()[0] == "Helvetica":
        for a, b in _LATIN1_REPLACE.items():
            s = s.replace(a, b)
        return s.encode("latin-1", "replace").decode("latin-1")
    if _ARABIC.search(s):
        try:
            import arabic_reshaper  # type: ignore[import-untyped]
            from bidi.algorithm import get_display  # type: ignore[import-untyped]

            return str(get_display(arabic_reshaper.reshape(s)))
        except ImportError:
            return s
    return s


def t(s: Any) -> str:
    """Plain text for a Paragraph."""
    return escape(shape(str(s)))


# ------------------------------------------------------------------ styles


@dataclass(frozen=True)
class Styles:
    body: Any
    small: Any
    cell: Any
    cell_b: Any
    h1: Any
    h2: Any
    h3: Any
    caption: Any
    title: Any
    subtitle: Any
    note: Any
    toc1: Any
    toc2: Any


def styles() -> Styles:
    from reportlab.lib import colors  # type: ignore[import-untyped]
    from reportlab.lib.styles import ParagraphStyle  # type: ignore[import-untyped]

    reg, bold = fonts()
    body = ParagraphStyle("Body", fontName=reg, fontSize=9, leading=12, spaceAfter=4)
    return Styles(
        body=body,
        small=ParagraphStyle("Small", parent=body, fontSize=7.5, leading=9.5),
        cell=ParagraphStyle("Cell", fontName=reg, fontSize=7, leading=8.5),
        cell_b=ParagraphStyle("CellB", fontName=bold, fontSize=7, leading=8.5),
        h1=ParagraphStyle(
            keepWithNext=1,
            name="H1",
            fontName=bold,
            fontSize=14,
            leading=18,
            spaceBefore=6,
            spaceAfter=8,
            textColor=colors.HexColor("#1f3a5f"),
        ),
        h2=ParagraphStyle(
            keepWithNext=1,
            name="H2",
            fontName=bold,
            fontSize=11,
            leading=14,
            spaceBefore=8,
            spaceAfter=4,
            textColor=colors.HexColor("#1f3a5f"),
        ),
        h3=ParagraphStyle(
            keepWithNext=1,
            name="H3",
            fontName=bold,
            fontSize=9.5,
            leading=12,
            spaceBefore=6,
            spaceAfter=3,
        ),
        caption=ParagraphStyle(
            keepWithNext=1,
            name="Caption",
            fontName=reg,
            fontSize=8,
            leading=10,
            spaceBefore=2,
            spaceAfter=8,
            textColor=colors.HexColor("#333333"),
        ),
        title=ParagraphStyle(
            "Title",
            fontName=bold,
            fontSize=24,
            leading=30,
            spaceAfter=10,
            textColor=colors.HexColor("#1f3a5f"),
        ),
        subtitle=ParagraphStyle("Subtitle", fontName=reg, fontSize=14, leading=18, spaceAfter=6),
        note=ParagraphStyle(
            "Note", parent=body, fontSize=8, leading=10.5, textColor=colors.HexColor("#8a4b00")
        ),
        toc1=ParagraphStyle("TOC1", fontName=bold, fontSize=9.5, leading=13, leftIndent=0),
        toc2=ParagraphStyle("TOC2", fontName=reg, fontSize=8.5, leading=11, leftIndent=14),
    )


STATUS_COLOR = {
    "PASS": "#1b7f3b",
    "FAIL": "#b00020",
    "INCOMPLETE": "#b35c00",
    "NOT_VALIDATED": "#b35c00",
    "NOT_IMPLEMENTED": "#6d6d6d",
    "NOT_APPLICABLE": "#6d6d6d",
    "WARNING": "#b35c00",
    "ERROR": "#b00020",
    "NOT RUN": "#b00020",
    "VALIDATED": "#1b7f3b",
}


# ------------------------------------------------------------------ flowables


def _flowables() -> dict[str, Any]:
    from reportlab.platypus import Flowable  # type: ignore[import-untyped]

    class FigureFlowable(Flowable):  # type: ignore[misc]
        """A vector figure drawn from a Sheet (paper mm) at a given width."""

        def __init__(self, sheet: Sheet, width: float) -> None:
            super().__init__()
            self.sheet = sheet
            self.k = width / sheet.width
            self.width = width
            self.height = sheet.height * self.k

        def wrap(self, aw: float, ah: float) -> tuple[float, float]:
            return self.width, self.height

        def draw(self) -> None:
            c = self.canv
            c.saveState()
            c.setStrokeColorRGB(0.75, 0.75, 0.75)
            c.setLineWidth(0.4)
            c.rect(0, 0, self.width, self.height)
            c.scale(self.k, self.k)
            draw_entities(c, self.sheet.entities)
            c.restoreState()

    class SheetPage(Flowable):  # type: ignore[misc]
        """A drawing sheet filling an A3 landscape page."""

        def __init__(self, sheet: Sheet) -> None:
            super().__init__()
            self.sheet = sheet

        def wrap(self, aw: float, ah: float) -> tuple[float, float]:
            self.k = min(aw / self.sheet.width, ah / self.sheet.height) * 0.999
            return self.sheet.width * self.k, self.sheet.height * self.k

        def draw(self) -> None:
            c = self.canv
            c.saveState()
            c.scale(self.k, self.k)
            draw_entities(c, self.sheet.entities)
            c.restoreState()

    return {"FigureFlowable": FigureFlowable, "SheetPage": SheetPage}


# ------------------------------------------------------------------ builder


class _Story:
    """Collects the flowables with numbered headings, tables and figures."""

    def __init__(self, st: Styles, units: Units) -> None:
        from reportlab.lib.units import mm  # type: ignore[import-untyped]

        self.st = st
        self.u = units
        self.items: list[Any] = []
        self.sec = [0, 0]
        self.n_table = 0
        self.n_fig = 0
        self.width = 170 * mm
        self.fl = _flowables()

    # headings ---------------------------------------------------------
    def h1(self, title: str) -> None:
        from reportlab.platypus import CondPageBreak  # type: ignore[import-untyped]
        from reportlab.platypus import Paragraph as P  # type: ignore[import-untyped]

        self.sec = [self.sec[0] + 1, 0]
        self.items.append(CondPageBreak(120))
        self.items.append(P(t(f"{self.sec[0]}  {title}"), self.st.h1))

    def h2(self, title: str) -> None:
        from reportlab.platypus import CondPageBreak  # type: ignore[import-untyped]
        from reportlab.platypus import Paragraph as P  # type: ignore[import-untyped]

        self.sec[1] += 1
        self.items.append(CondPageBreak(80))
        self.items.append(P(t(f"{self.sec[0]}.{self.sec[1]}  {title}"), self.st.h2))

    def h3(self, title: str) -> None:
        from reportlab.platypus import Paragraph as P  # type: ignore[import-untyped]

        self.items.append(P(t(title), self.st.h3))

    # text -------------------------------------------------------------
    def p(self, text: str, style: Any = None, markup: bool = False) -> None:
        from reportlab.platypus import Paragraph as P  # type: ignore[import-untyped]

        self.items.append(P(text if markup else t(text), style or self.st.body))

    def note(self, text: str) -> None:
        self.p(text, self.st.note)

    def bullets(self, lines: Iterable[str], style: Any = None) -> None:
        from reportlab.platypus import Paragraph as P  # type: ignore[import-untyped]

        for line in lines:
            self.items.append(P("• " + t(line), style or self.st.body))

    def status(self, label: str, status: str) -> None:
        col = STATUS_COLOR.get(status, "#000000")
        self.p(f'{t(label)}: <font color="{col}"><b>{t(status)}</b></font>', markup=True)

    def spacer(self, h: float = 6) -> None:
        from reportlab.platypus import Spacer  # type: ignore[import-untyped]

        self.items.append(Spacer(1, h))

    # tables -----------------------------------------------------------
    def table(
        self,
        caption: str,
        header: list[str],
        rows: list[list[Any]],
        widths: list[float] | None = None,
        status_col: int | None = None,
    ) -> None:
        """A numbered table (caption above). ``widths`` are fractions of the
        text width. Cells are strings; a status column is coloured."""
        from reportlab.lib import colors  # type: ignore[import-untyped]
        from reportlab.platypus import LongTable, TableStyle  # type: ignore[import-untyped]
        from reportlab.platypus import Paragraph as P  # type: ignore[import-untyped]

        self.n_table += 1
        self.items.append(P(t(f"Table {self.n_table}. {caption}"), self.st.caption))
        if not rows:
            self.p("(none)", self.st.small)
            return
        data = [[P(t(h), self.st.cell_b) for h in header]]
        for r in rows:
            cells = []
            for k, v in enumerate(r):
                s = t(v)
                if status_col is not None and k == status_col:
                    col = STATUS_COLOR.get(str(v), "#000000")
                    s = f'<font color="{col}"><b>{s}</b></font>'
                cells.append(P(s, self.st.cell))
            data.append(cells)
        n = len(header)
        fr = widths or [1 / n] * n
        tot = sum(fr)
        tbl = LongTable(data, colWidths=[self.width * f / tot for f in fr], repeatRows=1)
        style = [
            ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#9aa5b1")),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e3e9f0")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 1.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
            ("LEFTPADDING", (0, 0), (-1, -1), 2.5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 2.5),
        ]
        for i in range(2, len(data), 2):
            style.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#f6f8fa")))
        tbl.setStyle(TableStyle(style))
        self.items.append(tbl)
        self.spacer(6)

    def kv(self, caption: str, pairs: list[tuple[str, Any]]) -> None:
        self.table(caption, ["Item", "Value"], [[k, v] for k, v in pairs], [0.4, 0.6])

    # figures ----------------------------------------------------------
    def figure(self, sheet: Sheet, caption: str) -> None:
        from reportlab.platypus import KeepTogether  # type: ignore[import-untyped]
        from reportlab.platypus import Paragraph as P  # type: ignore[import-untyped]

        self.n_fig += 1
        head: list[Any] = []  # a heading just before the figure stays on its page
        while (
            self.items
            and isinstance(self.items[-1], P)
            and self.items[-1].style.name in ("H1", "H2", "H3")
        ):
            head.insert(0, self.items.pop())
        self.items.append(
            KeepTogether(
                [
                    *head,
                    self.fl["FigureFlowable"](sheet, self.width),
                    P(t(f"Figure {self.n_fig}. {caption}"), self.st.caption),
                ]
            )
        )


# ------------------------------------------------------------------ helpers


def _status_of(item_status: str | None) -> str:
    return item_status or "-"


def _gen(case: Any) -> dict[str, Any]:
    return dict(case.generated_by or {})


def _fmt_param(v: Any) -> str:
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, float):
        return num(v, 4)
    return str(v)


def _split_params(cases: list[Any]) -> tuple[list[tuple[str, Any]], list[str]]:
    """Generator parameters common to all cases, and the keys that differ."""
    gens = [_gen(c) for c in cases]
    keys: list[str] = []
    for g in gens:
        keys += [k for k in g if k not in keys]
    common, differ = [], []
    for k in keys:
        vals = [g.get(k) for g in gens]
        if all(v == vals[0] for v in vals):
            common.append((k, vals[0]))
        else:
            differ.append(k)
    return common, differ


def _variant_combo(rd: ReportData) -> dict[str, str]:
    if rd.design is None:
        return {}
    return {v.id: v.combination for v in rd.design.variants}


CONN_UNIT: dict[str, Kind] = {
    "plate_flexure": "moment",
    "plate_flexural_rupture": "moment",
    "bolt_rupture": "moment",
    "end_plate_yielding": "moment",
    "column_flange_yielding": "moment",
    "plate_bending_compression": "moment_per_length",
    "plate_bending_uplift": "moment_per_length",
    "web_weld_tension": "force_per_length",
    "stiffener_thickness": "length",
    "stiffener_buckling": "ratio",
    "anchor_interaction": "ratio",
}


def conn_unit(connection: str, check: str) -> Kind:
    if check == "weld" and connection == "shear_tab":
        return "force_per_length"
    return CONN_UNIT.get(check, "force")


MEMBER_UNIT: dict[str, Kind] = {
    "flexure_major": "moment",
    "flexure_minor": "moment",
    "combined": "ratio",
}

PURLIN_UNIT: dict[str, Kind] = {
    "flexure_in": "moment",
    "flexure_out": "moment",
    "shear": "force",
    "bending_shear": "ratio",
    "deflection": "length",
}


def _nm(name: str | None) -> str:
    """A check name that can wrap in a narrow column."""
    return (name or "-").replace("_", " ")


def _details(d: dict[str, float]) -> str:
    return ", ".join(f"{k} = {num(v, 4)}" for k, v in d.items())


# ------------------------------------------------------------------ sections


def _cover(s: _Story, rd: ReportData, summary: dict[str, Any]) -> None:
    from reportlab.platypus import Paragraph as P  # type: ignore[import-untyped]

    info = rd.doc.project
    s.spacer(60)
    s.items.append(P(t(REPORT_TITLE), s.st.title))
    s.items.append(P(t(info.name), s.st.subtitle))
    s.spacer(10)
    rows = [
        ("Location", info.location or "-"),
        ("Client", info.client or "-"),
        ("Engineer (as entered in the project)", info.engineer or "-"),
        ("Building type", info.building_type.value),
        ("Risk category (ASCE 7-22 Table 1.5-1)", info.risk_category.value),
        ("Design codes", f"{rd.doc.codes.steel.value}, {rd.doc.codes.loads.value}"),
        ("Design method", rd.method),
        ("Units", "SI (kN, m, mm, MPa)" if not s.u.us else "US (kip, ft, in, ksi)"),
        ("Revision", info.revision),
        ("Report date", rd.ctx.title.date),
        (
            "Program",
            f"Steel Design Pro, engine {rd.engine_version}, schema {rd.doc.schema_version}",
        ),
    ]
    s.table("Project and report data", ["Item", "Value"], [list(r) for r in rows], [0.4, 0.6])
    s.status("Overall result", summary["overall"])
    s.p(summary["sentence"])
    s.spacer(8)
    s.note(NOT_APPROVED)


def _project(s: _Story, rd: ReportData) -> None:
    info = rd.doc.project
    s.h1("Project information")
    s.kv("Project", [
        ("Project name", info.name), ("Location", info.location or "-"),
        ("Client", info.client or "-"), ("Engineer (as entered)", info.engineer or "-"),
        ("Building type", info.building_type.value),
        ("Risk category", info.risk_category.value),
        ("Description", info.description or "-"),
        ("Project created", info.created_at.date().isoformat()),
        ("Project last saved", info.updated_at.isoformat(timespec="minutes")),
    ])  # fmt: skip
    s.h2("Revision")
    s.table("Revision information", ["Revision", "Date", "Description"],
            [[info.revision, rd.ctx.title.date, "Issued for review (computer output)"]],
            [0.2, 0.25, 0.55])  # fmt: skip
    s.p("Earlier revisions are not stored in the project file; only the current revision is "
        "listed.")  # fmt: skip


def _codes(s: _Story, rd: ReportData) -> None:
    s.h1("Design codes and standards")
    s.table("Codes used", ["Subject", "Standard", "Use in this report"], [
        ["Steel design", rd.doc.codes.steel.value,
         f"Member design ({rd.method}), Direct Analysis Method, connections (Chapter J)"],
        ["Loads", rd.doc.codes.loads.value,
         ("Load combinations (Chapter 2), roof live load (Chapter 4), wind (Chapters 26-28, 30), "
         "seismic ELF (Chapter 12) where generated")],
        ["Cold-formed members", "AISI S100-16", "Purlins and girts (Direct Strength Method)"],
        ["Connections", "AISC Design Guides 1 and 4, ACI 318-19 Chapter 17",
         "Base plates, end plates, anchor rods"],
    ], [0.18, 0.3, 0.52])  # fmt: skip
    s.h2("Result status labels")
    s.table("Status labels used in this report", ["Label", "Meaning"], [
        ["PASS", "Checked: demand does not exceed the available strength."],
        ["FAIL", "Checked: demand exceeds the available strength."],
        ["NOT_VALIDATED", ("Calculated, but the method or its inputs have not been verified "
                          "against an independent reference. Must be checked by the engineer.")],
        ["NOT_IMPLEMENTED", ("The limit state applies but the program does not check it. The "
                            "engineer must check it separately.")],
        ["INCOMPLETE", "Some required limit states were not checked."],
    ], [0.22, 0.78], status_col=0)  # fmt: skip


def _assumptions(s: _Story, rd: ReportData) -> None:
    s.h1("Design assumptions")
    lines = [
        (
            "Units inside the program: N, mm, MPa. Values in this report are converted to the "
            "project unit system with exact factors."
        ),
        "Global axes: X across the building width, Y along the length, Z vertical (up).",
        (
            "Member forces are given in the member local axes: N axial (tension positive), Vy and "
            "Vz shear, T torsion, My major-axis moment, Mz minor-axis moment."
        ),
        (
            "Reactions are the forces the supports apply to the structure (applied loads plus "
            "reactions equal zero)."
        ),
        (
            "Load cases are analysed first-order (linear elastic). The reactions, displacements and "
            "member forces reported are first-order results of the load cases and combinations."
        ),
        (
            "Member design uses separate second-order analyses with the Direct Analysis Method "
            "(see section on member design), not the first-order results."
        ),
        (
            f"Serviceability limits (project criteria entered by the user): vertical L/"
            f"{num(rd.limits.vertical_ratio)}, drift H/{num(rd.limits.drift_ratio)}, wind load "
            f"factor for drift {num(rd.limits.wind_factor)}."
        ),
    ]
    if rd.doc.model.plane == "XZ":
        lines.append("The model is a single plane frame (XZ plane).")
    s.bullets(lines)
    warns = [i for i in rd.issues if i.severity == "warning"] + [
        i for i in rd.issues if i.severity == "error"
    ]
    if warns:
        s.h2("Model check")
        s.table("Model check messages", ["Severity", "Code", "Message"],
                [[i.severity.upper(), i.code, i.message] for i in warns], [0.12, 0.2, 0.68])  # fmt: skip
    if rd.warnings:
        s.h2("Input warnings")
        s.bullets(rd.warnings)


def _geometry(s: _Story, rd: ReportData) -> None:
    ctx, u = rd.ctx, s.u
    m = rd.doc.model
    s.h1("Geometry")
    if not ctx.members:
        s.p("The model has no members.")
        return
    xs = [n.x for n in ctx.nodes.values()]
    ys = [n.y for n in ctx.nodes.values()]
    zs = [n.z for n in ctx.nodes.values()]
    pairs = [
        ("Model", "3D" if m.plane == "3D" else "Plane frame (XZ)"),
        ("Nodes / members / supports", f"{len(m.nodes)} / {len(m.members)} / {len(m.supports)}"),
        (f"Extent X × Y × Z ({u.unit('long')})",
         (f"{u.fmt('long', max(xs) - min(xs))} × {u.fmt('long', max(ys) - min(ys))} × "
         f"{u.fmt('long', max(zs) - min(zs))}")),
        ("Grid lines across (lettered)",
         ", ".join(f"{ctx.grids.letter(x)} = {u.fmt('long', x)}" for x in ctx.grids.xs) or "-"),
        ("Grid lines along (numbered)",
         ", ".join(f"{ctx.grids.number(y)} = {u.fmt('long', y)}" for y in ctx.grids.ys) or "-"),
    ]  # fmt: skip
    if m.template is not None:
        pairs.append(("Generated from template", m.template.name))
    s.kv("Geometry summary", pairs)
    if m.template is not None:
        s.table("Template inputs (as recorded, engine units mm and degrees)", ["Input", "Value"],
                [[k, _fmt_param(v)] for k, v in m.template.params.items()], [0.4, 0.6])  # fmt: skip
    s.figure(geometry_figure(ctx), "Structural model" + (
        " (isometric view)" if m.plane == "3D" else " (elevation; member id and mark, node ids)"))  # fmt: skip
    s.h2("Nodes")
    s.table(f"Node coordinates ({u.unit('long')})", ["Node", "X", "Y", "Z", "Support"], [
        [n.id, u.fmt("long", n.x, 4), u.fmt("long", n.y, 4), u.fmt("long", n.z, 4),
         _support_text(rd, n.id)]
        for n in sorted(ctx.nodes.values(), key=lambda n: n.id)
    ], [0.12, 0.18, 0.18, 0.18, 0.34])  # fmt: skip
    s.h2("Members")
    s.table(f"Members (length in {u.unit('long')})",
            ["Member", "Mark", "Role", "Node i", "Node j", "Section", "Material", "Length",
             "Releases"],
            [[mm.id, ctx.marks.get(mm.id, ""), ROLE_NAME[mm.role], mm.node_i, mm.node_j,
              ctx.section_name(mm.section), ctx.material_name(mm.material),
              u.fmt("long", ctx.length(mm), 4), _releases(mm)]
             for mm in sorted(ctx.members, key=lambda x: x.id)],
            [0.08, 0.07, 0.11, 0.07, 0.07, 0.2, 0.17, 0.1, 0.13])  # fmt: skip


def _support_text(rd: ReportData, node: int) -> str:
    sp = next((x for x in rd.doc.model.supports if x.node == node), None)
    if sp is None:
        return ""
    fixed = [n for n, v in (("ux", sp.ux), ("uy", sp.uy), ("uz", sp.uz), ("rx", sp.rx),
                            ("ry", sp.ry), ("rz", sp.rz)) if v]  # fmt: skip
    return "restrained " + " ".join(fixed)


def _releases(m: Any) -> str:
    out = []
    for end, r in (("i", m.release_i), ("j", m.release_j)):
        rel = [n for n, v in (("T", r.torsion), ("My", r.my), ("Mz", r.mz)) if v]
        if rel:
            out.append(f"{end}: {' '.join(rel)}")
    if m.element == "truss":
        out.append("truss element")
    return "; ".join(out) or "-"


def _materials(s: _Story, rd: ReportData) -> None:
    ctx, u = rd.ctx, s.u
    s.h1("Materials")
    ids = sorted({m.material for m in ctx.members if m.material})
    rows = []
    for mid in ids:
        mat = ctx.material(mid)
        if mat is None:
            rows.append([mid, "not found", "", "", "", "", "", ""])
            continue
        rows.append([mid, mat.name, mat.standard or "-", u.fmt("stress", mat.Fy),
                     u.fmt("stress", mat.Fu), u.fmt("stress", mat.E, 4), num(mat.nu, 3),
                     u.fmt("density", mat.density, 4)])  # fmt: skip
    s.table(f"Materials used by the members (stresses in {u.unit('stress')}, density in "
            f"{u.unit('density')})", ["Id", "Name", "Standard", "Fy", "Fu", "E", "ν", "Density"],
            rows, [0.12, 0.2, 0.2, 0.09, 0.09, 0.1, 0.07, 0.13])  # fmt: skip


def _sections(s: _Story, rd: ReportData) -> None:
    ctx, u = rd.ctx, s.u
    s.h1("Sections")
    rows = []
    for sid, sec in ctx.sections.items():
        p = ctx.props.get(sid)
        used = [m for m in ctx.members if m.section == sid]
        mass = ctx.mass_per_m(sid, used[0].material) if used else None
        if p is None:
            rows.append([sid, section_label(sec), "not resolved", "-", "-", "-", "-", "-", "-",
                         "-", "-"])  # fmt: skip
            continue
        rows.append([sid, section_label(sec), p.source, u.fmt("area", p.A, 4),
                     u.fmt("inertia", p.Ix, 4), u.fmt("inertia", p.Iy, 4),
                     u.fmt("modulus", p.Zx, 4), u.fmt("length", p.rx, 3),
                     u.fmt("length", p.ry, 3), u.fmt("mass_per_length", mass, 3),
                     str(len(used))])  # fmt: skip
    s.table(f"Section properties (A {u.unit('area')}, I {u.unit('inertia')}, Zx "
            f"{u.unit('modulus')}, r {u.unit('length')}, mass {u.unit('mass_per_length')} from A × density)",
            ["Id", "Section", "Source", "A", "Ix", "Iy", "Zx", "rx", "ry", "Mass", "Members"],
            rows, [0.06, 0.14, 0.2, 0.08, 0.08, 0.08, 0.08, 0.07, 0.07, 0.07, 0.07])  # fmt: skip
    missing = [w for w in rd.ctx.warnings if w.startswith("Section")]
    if missing:
        s.note("Sections that could not be resolved (their members are not analysed or "
               "designed): " + "; ".join(missing))  # fmt: skip


def _loads(s: _Story, rd: ReportData) -> None:
    u = s.u
    cases = list(rd.doc.model.load_cases)
    s.h1("Loads")
    if not cases:
        s.p("The model has no load cases.")
        return
    s.h2("Load cases")
    s.table("Load cases", ["Id", "Type", "Name", "Self-weight", "Nodal loads", "Member loads",
                           "Generated by", "Status"],
            [[c.id, c.type.value, c.name or "-", "yes" if c.self_weight else "no",
              len(c.nodal_loads), len(c.member_loads), _gen(c).get("generator", "user"),
              c.status] for c in cases],
            [0.07, 0.06, 0.25, 0.09, 0.08, 0.09, 0.2, 0.16], status_col=7)  # fmt: skip
    for c in cases:
        gen = _gen(c)
        if c.type in (LoadType.WIND, LoadType.SEISMIC, LoadType.SNOW):
            continue  # in their own sections
        if gen or c.notes:
            s.h3(f"Load case {c.id}: {c.name or c.type.value}")
            if gen:
                s.table(f"Inputs of load case {c.id} (as recorded by the generator, engine units)",
                        ["Input", "Value"], [[k, _fmt_param(v)] for k, v in gen.items()],
                        [0.4, 0.6])  # fmt: skip
            s.bullets(c.notes, s.st.small)
    s.h2("Applied loads")
    rows = []
    for c in cases:
        for nl in c.nodal_loads:
            comps = [(n, getattr(nl, n)) for n in ("fx", "fy", "fz")]
            mcomps = [(n, getattr(nl, n)) for n in ("mx", "my", "mz")]
            txt = ", ".join(f"{n.upper()} = {u.fmt('force', v, 4)}" for n, v in comps if v)
            txt2 = ", ".join(f"{n.upper()} = {u.fmt('moment', v, 4)}" for n, v in mcomps if v)
            rows.append(
                [c.id, f"node {nl.node}", "nodal", "", "; ".join(x for x in (txt, txt2) if x)]
            )
        for ml in c.member_loads:
            if ml.kind == "uniform":
                w2 = ml.w1 if ml.w2 is None else ml.w2
                val = (f"w = {u.fmt('force_per_length', ml.w1, 4)}" if w2 == ml.w1 else
                       f"w1 = {u.fmt('force_per_length', ml.w1, 4)}, "
                       f"w2 = {u.fmt('force_per_length', w2, 4)}")  # fmt: skip
                where = f"{num(ml.x1, 3)}-{num(ml.x2, 3)} L"
            else:
                val = f"P = {u.fmt('force', ml.p, 4)}"
                where = f"{num(ml.x, 3)} L"
            proj = " (projected)" if ml.projected else ""
            rows.append(
                [c.id, f"member {ml.member}", f"{ml.kind} {ml.direction}{proj}", where, val]
            )
    s.table(f"Loads of the load cases (forces {u.unit('force')}, distributed "
            f"{u.unit('force_per_length')}; self-weight is added by the program where marked)",
            ["Case", "Applied to", "Kind / direction", "Position", "Value"], rows,
            [0.08, 0.14, 0.22, 0.16, 0.4])  # fmt: skip


def _generated_section(s: _Story, rd: ReportData, title: str, types: tuple[LoadType, ...],
                       none_text: str) -> None:  # fmt: skip
    cases = [c for c in rd.doc.model.load_cases if c.type in types]
    s.h2(title)
    if not cases:
        s.p(none_text)
        return
    common, differ = _split_params(cases)
    if common:
        s.table(f"{title}: inputs common to the load cases (as recorded, engine units)",
                ["Input", "Value"], [[k, _fmt_param(v)] for k, v in common], [0.4, 0.6])  # fmt: skip
    hdr = ["Case", "Name", *differ, "Status"]
    s.table(f"{title}: load cases", hdr,
            [[c.id, c.name or "-", *(_fmt_param(_gen(c).get(k, "-")) for k in differ), c.status]
             for c in cases], status_col=len(hdr) - 1)  # fmt: skip
    notes: list[str] = []
    for c in cases:
        notes += [n for n in c.notes if n not in notes]
    if notes:
        s.h3("Calculation notes recorded by the generator")
        s.bullets(notes, s.st.small)
    if any(c.status != "VALIDATED" for c in cases):
        s.note("Load cases marked NOT_VALIDATED have not been verified against the standard "
               "and must be checked by the engineer.")  # fmt: skip


def _environmental(s: _Story, rd: ReportData) -> None:
    s.h1("Wind, snow and seismic loads")
    _generated_section(
        s, rd, "Wind loads", (LoadType.WIND,), "No wind load case is defined in the model."
    )
    _generated_section(
        s,
        rd,
        "Snow and rain loads",
        (LoadType.SNOW, LoadType.RAIN),
        "No snow or rain load case is defined. This program version does not generate snow or "
        "rain loads (deferred). The engineer must confirm that snow and rain loads do not apply "
        "at the site or add them.",
    )
    _generated_section(
        s, rd, "Seismic loads", (LoadType.SEISMIC,), "No seismic load case is defined in the model."
    )


def _combinations(s: _Story, rd: ReportData) -> None:
    combos = list(rd.doc.model.combinations)
    s.h1("Load combinations")
    if not combos:
        s.p("The model has no load combinations.")
        return
    s.table("Load combinations (factors × load cases)", ["Id", "Combination", "Method", "Source",
                                                        "Status"],
            [[c.id, " + ".join(f"{num(f, 3)} {k}" for k, f in c.factors.items()), c.method,
              c.clause or ("generated" if c.generated else "user"), c.status] for c in combos],
            [0.08, 0.5, 0.08, 0.2, 0.14], status_col=4)  # fmt: skip
    other = [c for c in combos if c.method != rd.method]
    if other:
        s.p(f"{len(other)} combinations of the other design method are listed but not used for "
            f"the {rd.method} design.")  # fmt: skip


def _analysis(s: _Story, rd: ReportData) -> None:
    s.h1("Analysis method")
    a = rd.analysis
    if a is None:
        s.status("Analysis", "NOT RUN")
        s.p(f"The analysis could not be run: {rd.analysis_error}")
        return
    s.p(a.label)
    s.status("Analysis status", a.status)
    if a.warnings:
        s.bullets(a.warnings)
    s.h2("Equilibrium check")
    u = s.u
    rows = []
    for rs in [*a.cases, *a.combinations]:
        e = rs.equilibrium
        rows.append([rs.id, rs.kind, *(u.fmt("force", v, 4) for v in e.applied[:3]),
                     *(u.fmt("force", v, 4) for v in e.reactions[:3]), f"{e.residual_ratio:.1e}",
                     "PASS" if e.ok else "FAIL"])  # fmt: skip
    s.table(f"Sum of applied loads and of reactions ({u.unit('force')})",
            ["Set", "Kind", "ΣFx load", "ΣFy load", "ΣFz load", "ΣFx reac.", "ΣFy reac.",
             "ΣFz reac.", "Residual", "Check"], rows,
            [0.07, 0.13, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.07], status_col=9)  # fmt: skip


def _reactions(s: _Story, rd: ReportData) -> None:
    a, u = rd.analysis, s.u
    s.h1("Support reactions")
    if a is None:
        s.p(f"Not available: {rd.analysis_error}")
        return
    comps = ["Fx", "Fy", "Fz", "Mx", "My", "Mz"]
    for rs in a.cases:
        s.table(f"Reactions, load case {rs.id} {rs.name} ({u.unit('force')}, "
                f"{u.unit('moment')})", ["Node", *comps],
                [[int(r[0]), *(u.fmt("force", v, 4) for v in r[1:4]),
                  *(u.fmt("moment", v, 4) for v in r[4:7])] for r in rs.reactions])  # fmt: skip
    if a.combinations:
        rows = []
        for k, c in enumerate(comps):
            kind: Kind = "force" if k < 3 else "moment"
            nodes = sorted({int(r[0]) for r in a.combinations[0].reactions})
            for n in nodes:
                vals = [(r[k + 1], rs.id) for rs in a.combinations for r in rs.reactions
                        if int(r[0]) == n]  # fmt: skip
                if not vals or max(abs(v) for v, _ in vals) < 1.0:  # below 1 N (N mm): round-off
                    continue
                hi = max(vals)
                lo = min(vals)
                rows.append([n, c, f"{u.fmt(kind, hi[0], 4)} ({hi[1]})",
                             f"{u.fmt(kind, lo[0], 4)} ({lo[1]})"])  # fmt: skip
        s.table(f"Reaction envelope of the combinations, with the combination that gives each "
                f"value ({u.unit('force')}, {u.unit('moment')})",
                ["Node", "Component", "Maximum (combination)", "Minimum (combination)"], rows,
                [0.12, 0.14, 0.37, 0.37])  # fmt: skip


def _displacements(s: _Story, rd: ReportData) -> None:
    a, u = rd.analysis, s.u
    s.h1("Displacements")
    if a is None:
        s.p(f"Not available: {rd.analysis_error}")
        return
    s.table(f"Largest nodal translation of each result set ({u.unit('length')})",
            ["Set", "Kind", "Name", "Node", "Translation"],
            [[rs.id, rs.kind, rs.name, int(rs.max_displacement[0]),
              u.fmt("length", rs.max_displacement[1], 3)] for rs in [*a.cases, *a.combinations]],
            [0.1, 0.12, 0.48, 0.1, 0.2])  # fmt: skip
    s.p("Deflection and drift checks against the project limits are given in the section on "
        "deflection checks.")  # fmt: skip


def _governing_set(a: AnalysisResults) -> ResultSet:
    sets = a.combinations or a.cases
    return max(sets, key=lambda rs: max_component(rs, 4))


def _diagrams(s: _Story, rd: ReportData) -> None:
    a, u, ctx = rd.analysis, s.u, rd.ctx
    s.h1("Member forces")
    if a is None:
        s.p(f"Not available: {rd.analysis_error}")
        return
    rs = _governing_set(a)
    y = governing_plane(ctx, rs)
    members = plane_members(ctx, y)
    where = "" if rd.doc.model.plane != "3D" else (
        f" in the frame plane Y = {u.fmt('long', y)} {u.unit('long')}"
        f" (grid {ctx.grids.number(y) or '-'})")  # fmt: skip
    s.p(f"Diagrams are shown for {rs.kind} {rs.id} ({rs.name}), the result set with the largest "
        f"major-axis moment{where}. First-order results.")  # fmt: skip
    if members:
        s.h2("Deflected shape")
        sheet, _ = deflected_figure(ctx, a, rs, members, u)
        s.figure(sheet, f"Deflected shape, {rs.id} {rs.name} (largest translation "
                        f"{u.fmt('length', rs.max_displacement[1], 3, True)} at node "
                        f"{int(rs.max_displacement[0])})")  # fmt: skip
        ids = {m.id for m in members}
        for comp in ("N", "Vz", "My", "T"):
            idx, label, _kind = COMPONENTS[comp]
            if comp == "T" and max_component(rs, idx, ids) < 1e-6 * max(
                max_component(rs, 4, ids), 1.0
            ):
                s.h2("Torsion")
                s.p(f"Torsion in this frame plane under {rs.id} is negligible (largest |T| "
                    f"below 10^-6 of the largest major-axis moment). Torsion of all members is listed in the table below.")  # fmt: skip
                continue
            s.h2(label.split(" (")[0])
            s.figure(diagram_figure(ctx, a, rs, members, comp, u), f"{label}, {rs.id} {rs.name}")
    s.h2("Member force envelope")
    rows = []
    sets = a.combinations or a.cases
    for m in sorted(ctx.members, key=lambda x: x.id):

        def ext(idx: int, kind: Kind, mode: str, mid: int = m.id) -> str:
            best: tuple[float, str] | None = None
            for r_s in sets:
                r = next((x for x in r_s.members if x.member == mid), None)
                if r is None:
                    continue
                vals = [row[idx] for row in r.forces]
                v = max(vals) if mode == "max" else min(vals) if mode == "min" else max(
                    vals, key=abs)  # fmt: skip
                key = v if mode == "max" else -v if mode == "min" else abs(v)
                if best is None or key > (best[0] if mode == "max" else -best[0] if mode == "min"
                                          else abs(best[0])):  # fmt: skip
                    best = (v, r_s.id)
            if best is None:
                return "-"
            val = u.fmt(kind, best[0], 3)
            return val if val == "0" else f"{val} ({best[1]})"

        rows.append([m.id, ctx.marks.get(m.id, ""), ext(0, "force", "max"), ext(0, "force", "min"),
                     ext(2, "force", "abs"), ext(4, "moment", "abs"), ext(1, "force", "abs"),
                     ext(5, "moment", "abs"), ext(3, "moment", "abs")])  # fmt: skip
    s.table(f"Extreme member forces over the {'combinations' if a.combinations else 'load cases'}"
            f", with the set that gives each value (forces {u.unit('force')}, moments "
            f"{u.unit('moment')})",
            ["Member", "Mark", "N max", "N min", "Vz", "My", "Vy", "Mz", "T"], rows,
            [0.07, 0.06, 0.12, 0.12, 0.12, 0.13, 0.12, 0.13, 0.13])  # fmt: skip


def _design(s: _Story, rd: ReportData) -> None:
    d, u, ctx = rd.design, s.u, rd.ctx
    s.h1("Member design")
    if d is None:
        s.status("Member design", "NOT RUN")
        s.p(f"The member design could not be run: {rd.design_error}")
        return
    s.p(d.label)
    s.status("Design status", d.status)
    s.p(f"Design method {d.method}; {len(d.variants)} second-order analyses (one per "
        f"combination and notional load direction).")  # fmt: skip
    if d.warnings:
        s.bullets(d.warnings, s.st.note)
    vc = _variant_combo(rd)
    params = list(rd.doc.model.member_design)
    if params:
        s.table(f"Unbraced and effective lengths entered by the user ({u.unit('long')}; empty = "
                f"member length)", ["Member", "Lc major", "Lc minor", "Lc torsion", "Lb top (+z)",
                                    "Lb bottom (−z)"],
                [[p.member, *(u.fmt("long", getattr(p, k), 4) if getattr(p, k) else "member"
                              for k in ("lc_major", "lc_minor", "lc_torsion", "lb_pos", "lb_neg"))]
                 for p in params])  # fmt: skip
    else:
        s.p("Unbraced and effective lengths: the member length for every member (K = 1).")
    s.h2("Design summary")
    rows = []
    for md in sorted(d.members, key=lambda x: x.member):
        gov = next((c for c in md.checks if c.name == md.governing), None)
        rows.append([md.member, ctx.marks.get(md.member, ""), md.role, md.section,
                     ratio(md.ratio), _nm(md.governing), gov.clause if gov else "-",
                     f"{vc.get(gov.combination, gov.combination)}" if gov else "-",
                     u.fmt("long", gov.x, 3) if gov else "-", md.status])  # fmt: skip
    s.table(f"Member design summary (governing check; x from end i in {u.unit('long')})",
            ["Member", "Mark", "Role", "Section", "Ratio", "Governing", "Clause", "Combination",
             "x", "Status"], rows,
            [0.07, 0.06, 0.08, 0.14, 0.07, 0.12, 0.14, 0.13, 0.07, 0.12], status_col=9)  # fmt: skip
    s.h2("Governing checks")
    s.p("For each member mark, all checks of the member with the largest ratio. Demand and "
        "capacity are available strengths for the design method; the details are the values "
        "used in the equations (engine units N, mm, MPa).")  # fmt: skip
    by_mark: dict[str, Any] = {}
    for md in d.members:
        mk = ctx.marks.get(md.member, str(md.member))
        cur = by_mark.get(mk)
        if cur is None or (md.ratio or 0) > (cur.ratio or 0):
            by_mark[mk] = md
    for mk, md in sorted(by_mark.items()):
        s.h3(f"Mark {mk}: member {md.member}, {md.role}, {md.section}, {md.material}")
        lens = ", ".join(f"{k} = {u.fmt('long', v, 4)}" for k, v in md.lengths.items())
        if lens:
            s.p(f"Lengths used ({u.unit('long')}): {lens}", s.st.small)
        rows = []
        for c in md.checks:
            kind = MEMBER_UNIT.get(c.name, "force")
            rows.append([_nm(c.name), c.clause, c.limit_state, u.fmt(kind, c.demand, 4),
                         u.fmt(kind, c.capacity, 4), ratio(c.ratio),
                         vc.get(c.combination, c.combination), c.combination,
                         u.fmt("long", c.x, 3), _details(c.details)])  # fmt: skip
        s.table(f"Checks of member {md.member} (forces {u.unit('force')}, moments "
                f"{u.unit('moment')}, x {u.unit('long')})",
                ["Check", "Clause", "Limit state", "Demand", "Capacity", "Ratio", "Comb.",
                 "Analysis run", "x", "Details"], rows,
                [0.09, 0.08, 0.12, 0.08, 0.08, 0.06, 0.06, 0.08, 0.05, 0.3])  # fmt: skip
        if md.notes:
            s.bullets(md.notes, s.st.small)


def _purlins(s: _Story, rd: ReportData) -> None:
    u = s.u
    s.h1("Purlins and girts")
    if not rd.purlins:
        s.p("No purlin or girt design is saved in the project (Purlins and girts screen > Save).")
        return
    for it in rd.purlins:
        s.h2(it.title)
        if it.inputs is None:
            s.status("Design", "ERROR")
            s.p(it.error)
            continue
        i = it.inputs
        sec = i.section
        s.kv(f"{it.title}: inputs", [
            ("Section", (f"{'C' if sec.kind == 'cf_lipped_c' else 'Z'} D = {u.fmt('length', sec.D)}"
                        f", B = {u.fmt('length', sec.B)}, lip = {u.fmt('length', sec.lip)}, "
                        f"t = {u.fmt('length', sec.t)}, R = {u.fmt('length', sec.R)} "
                        f"{u.unit('length')}")),
            ("Material", i.material),
            ("Span (simple)", u.fmt("long", i.span, 4, True)),
            ("Spacing (tributary width)", u.fmt("long", i.spacing, 4, True)),
            ("Roof slope", f"{num(i.slope_deg, 3)}°"),
            ("Dead load (excl. self-weight)", u.fmt("pressure", i.dead_kpa, 3, True)),
            ("Roof live load", u.fmt("pressure", i.live_kpa, 3, True)),
            ("Wind toward / away from cladding",
             (f"{u.fmt('pressure', i.wind_in_kpa, 3, True)} / "
             f"{u.fmt('pressure', i.wind_out_kpa, 3, True)}")),
            ("Bridging lines per span", i.bridging),
            ("Uplift by the R method (I6.2.1)", "yes" if i.r_method else "no"),
            ("Deflection limits", (f"Lr: L/{num(i.deflection_live)}, W: L/{num(i.deflection_wind)}"
                                  f" × {num(i.wind_factor)}")),
            ("Design method", i.method),
        ])  # fmt: skip
        r = it.result
        if r is None:
            s.status("Design", "ERROR")
            s.p(it.error)
            continue
        s.p(r.label, s.st.small)
        s.status("Result", r.status)
        rows = [[_nm(c.name), c.clause, c.combination, u.fmt(PURLIN_UNIT.get(c.name, "force"), c.demand, 4),
                 u.fmt(PURLIN_UNIT.get(c.name, "force"), c.capacity, 4), ratio(c.ratio),
                 u.fmt("long", c.x, 3), _details(c.details)] for c in r.checks]  # fmt: skip
        s.table(f"{it.title}: strength checks (forces {u.unit('force')}, moments "
                f"{u.unit('moment')}, x {u.unit('long')})",
                ["Check", "Clause", "Combination", "Demand", "Capacity", "Ratio", "x", "Details"],
                rows, [0.1, 0.12, 0.12, 0.09, 0.09, 0.07, 0.06, 0.35])  # fmt: skip
        if r.warnings:
            s.bullets(r.warnings, s.st.note)
        if r.notes:
            s.bullets(r.notes, s.st.small)


def _connections(s: _Story, rd: ReportData) -> None:
    u = s.u
    s.h1("Connections")
    if not rd.connections:
        s.p("No connection design is saved in the project (Connections screen > Save).")
        return
    for it in rd.connections:
        s.h2(f"{it.title} (detail {it.detail})")
        if it.inputs is not None:
            data = it.inputs.model_dump()
            s.table(f"{it.title}: inputs (as saved, engine units N, mm, MPa)", ["Input", "Value"],
                    [[k, _fmt_param(v)] for k, v in data.items()], [0.4, 0.6])  # fmt: skip
        r = it.result
        if r is None:
            s.status("Design", "ERROR")
            s.p(it.error)
            continue
        s.p(r.label, s.st.small)
        s.status("Result", r.status)
        rows = []
        for c in r.checks:
            kind = conn_unit(it.key, c.name)
            rows.append([_nm(c.name), c.clause, c.limit_state, u.fmt(kind, c.demand, 4),
                         u.fmt(kind, c.capacity, 4), u.unit(kind), ratio(c.ratio),
                         _details(c.details)])  # fmt: skip
        s.table(f"{it.title}: checks", ["Check", "Clause", "Limit state", "Demand", "Capacity",
                                        "Unit", "Ratio", "Details"], rows,
                [0.13, 0.11, 0.15, 0.08, 0.08, 0.07, 0.06, 0.32])  # fmt: skip
        if r.not_checked:
            s.p("NOT IMPLEMENTED (not checked by the program, to be checked by the engineer):",
                s.st.note)  # fmt: skip
            s.bullets(r.not_checked, s.st.note)
        if r.warnings:
            s.bullets(r.warnings, s.st.note)
        if r.notes:
            s.bullets(r.notes, s.st.small)


def _dcr_rows(rd: ReportData) -> list[tuple[str, str, float | None, str, str, str]]:
    """(item, description, ratio, governing, source, status)."""
    out: list[tuple[str, str, float | None, str, str, str]] = []
    vc = _variant_combo(rd)
    if rd.design is not None:
        for md in rd.design.members:
            gov = next((c for c in md.checks if c.name == md.governing), None)
            comb = vc.get(gov.combination, gov.combination) if gov else "-"
            out.append((f"Member {md.member} ({rd.ctx.marks.get(md.member, '')})",
                        f"{md.role}, {md.section}", md.ratio,
                        _nm(md.governing), f"{gov.clause if gov else '-'}; {comb}", md.status))  # fmt: skip
        for dc in rd.design.serviceability:
            out.append((f"Member {dc.member}", f"{dc.kind} deflection", dc.ratio, "deflection",
                        f"case {dc.case}", dc.status))  # fmt: skip
    for p in rd.purlins:
        if p.result is not None:
            pg = next((c for c in p.result.checks + p.result.deflections
                       if c.name == p.result.governing), None)  # fmt: skip
            out.append((p.title, "cold-formed", p.result.ratio, _nm(p.result.governing),
                        f"{pg.clause}; {pg.combination}" if pg else "-", p.result.status))  # fmt: skip
        else:
            out.append((p.title, "cold-formed", None, "-", p.error, "ERROR"))
    for c in rd.connections:
        if c.result is not None:
            gov_c = next((x for x in c.result.checks if x.name == c.result.governing), None)
            out.append((c.title, f"detail {c.detail}", c.result.ratio, c.result.governing or "-",
                        gov_c.clause if gov_c else "-", c.result.status))  # fmt: skip
        else:
            out.append((c.title, f"detail {c.detail}", None, "-", c.error, "ERROR"))
    return out


def _dcr(s: _Story, rd: ReportData) -> None:
    s.h1("Demand to capacity ratios")
    rows = sorted(_dcr_rows(rd), key=lambda r: -(r[2] if r[2] is not None and
                                                  math.isfinite(r[2]) else 1e9))  # fmt: skip
    s.table("Demand / capacity ratio of every designed item, largest first",
            ["Item", "Description", "Ratio", "Governing", "Clause; combination", "Status"],
            [[a, b, ratio(c), d, e, f] for a, b, c, d, e, f in rows],
            [0.17, 0.22, 0.07, 0.14, 0.26, 0.14], status_col=5)  # fmt: skip


def _deflections(s: _Story, rd: ReportData) -> None:
    u = s.u
    s.h1("Deflection checks")
    lim = rd.limits
    s.p(f"Project criteria (entered by the user; the codes do not set these limits): vertical "
        f"deflection L/{num(lim.vertical_ratio)} under each L, Lr and S load case; lateral drift "
        f"H/{num(lim.drift_ratio)} under each W load case × {num(lim.wind_factor)}. First-order "
        f"analysis with nominal stiffness.")  # fmt: skip
    if rd.design is None:
        s.p(f"Not available: {rd.design_error}")
    elif not rd.design.serviceability:
        s.p("No member has a deflection check (no L, Lr, S or W load case acts on the members "
            "checked).")  # fmt: skip
    else:
        s.table(f"Frame deflection and drift ({u.unit('length')})",
                ["Member", "Mark", "Kind", "Case", "Displacement", "Limit", "Ratio", "Status"],
                [[c.member, rd.ctx.marks.get(c.member, ""), c.kind, c.case,
                  u.fmt("length", c.value, 3), u.fmt("length", c.limit, 3), ratio(c.ratio),
                  c.status] for c in rd.design.serviceability], status_col=7)  # fmt: skip
    for p in rd.purlins:
        if p.result is not None and p.result.deflections:
            s.table(f"{p.title}: deflection (Ieff, AISI S100-16 L2) ({u.unit('length')})",
                    ["Load", "Clause", "Deflection", "Limit", "Ratio"],
                    [[c.combination, c.clause, u.fmt("length", c.demand, 3),
                      u.fmt("length", c.capacity, 3), ratio(c.ratio)]
                     for c in p.result.deflections])  # fmt: skip


def _drawings(s: _Story, rd: ReportData, include: bool) -> None:
    s.h1("Drawings")
    s.table("Drawing register", ["Number", "Title", "Available", "Reason if not produced"],
            [[d.number, d.title, "yes" if d.available else "no", d.reason or "-"]
             for d in rd.drawings], [0.1, 0.35, 0.1, 0.45])  # fmt: skip
    if include and any(d.available for d in rd.drawings):
        s.p("The available drawings follow at the end of this report (A3 pages).")
    elif not include:
        s.p("The drawings are not attached to this report; they are issued separately.")


LIMITATIONS = [
    (
        "The program has not approved this design. Every result must be reviewed by a qualified "
        "engineer, who remains responsible for the design."
    ),
    (
        "Only the limit states named in the tables are checked. Items marked NOT_IMPLEMENTED, and "
        "anything not listed (for example fatigue, fire, vibration, ponding, foundations, "
        "erection stability), are not checked."
    ),
    (
        "Results marked NOT_VALIDATED come from methods or inputs not yet verified against an "
        "independent reference."
    ),
    "Snow and rain loads are not generated by this program version.",
    (
        "Section properties come from the section databases imported by the user (AISC Shapes "
        "Database v16.0, ArcelorMittal catalogue) or are calculated for built-up and cold-formed "
        "sections."
    ),
    (
        "The diagrams and tables of member forces are first-order results; member design uses its "
        "own second-order analyses (Direct Analysis Method)."
    ),
]


def _limitations(s: _Story, rd: ReportData) -> None:
    s.h1("Limitations")
    s.bullets(LIMITATIONS)
    extra: list[str] = []
    if rd.analysis is not None:
        extra += rd.analysis.warnings
    if rd.design is not None:
        extra += rd.design.warnings
    for c in rd.doc.model.load_cases:
        extra += [n for n in c.notes if "not generated" in n.lower() or "not " in n.lower()[:4]]
    extra = list(dict.fromkeys(extra))
    if extra:
        s.h2("Warnings reported by the calculations")
        s.bullets(extra, s.st.note)


def summarise(rd: ReportData) -> dict[str, Any]:
    rows = _dcr_rows(rd)
    statuses = [r[5] for r in rows]
    fails = statuses.count("FAIL")
    errors = statuses.count("ERROR") + (1 if rd.analysis is None else 0) + (
        1 if rd.design is None else 0)  # fmt: skip
    finite = [r[2] for r in rows if r[2] is not None and math.isfinite(r[2])]
    unvalidated = (rd.design is not None and rd.design.status != "VALIDATED") or any(
        c.status != "VALIDATED" for c in rd.doc.model.load_cases
    )
    incomplete = sum(1 for x in statuses if x in ("INCOMPLETE", "NOT_IMPLEMENTED"))
    if fails:
        overall = "FAIL"
        sentence = f"{fails} item(s) exceed their capacity or limit."
    elif errors:
        overall = "INCOMPLETE"
        sentence = "Some calculations could not be run (see the sections marked NOT RUN or ERROR)."
    elif incomplete:
        overall = "INCOMPLETE"
        sentence = f"{incomplete} item(s) have limit states that are not checked."
    elif not rows:
        overall = "INCOMPLETE"
        sentence = "No design results: the model has not been designed."
    elif unvalidated:
        overall = "NOT_VALIDATED"
        sentence = "All checked items pass, but some results are NOT VALIDATED."
    else:
        overall = "PASS"
        sentence = "All checked items pass."
    return {
        "overall": overall,
        "sentence": sentence,
        "fails": fails,
        "errors": errors,
        "items": len(rows),
        "max_ratio": max(finite) if finite else None,
        "unvalidated": unvalidated,
        "statuses": statuses,
    }


def _summary(s: _Story, rd: ReportData, sm: dict[str, Any]) -> None:
    s.h1("Final summary")
    st = sm["statuses"]
    counts = [[k, st.count(k)] for k in ("PASS", "FAIL", "INCOMPLETE", "NOT_IMPLEMENTED",
                                          "NOT_APPLICABLE", "ERROR") if st.count(k)]  # fmt: skip
    s.table("Results by status", ["Status", "Items"], counts, [0.5, 0.5], status_col=0)
    s.kv("Summary", [
        ("Items designed", sm["items"]),
        ("Largest ratio", ratio(sm["max_ratio"])),
        ("Analysis", rd.analysis.status if rd.analysis else f"NOT RUN: {rd.analysis_error}"),
        ("Member design", rd.design.status if rd.design else f"NOT RUN: {rd.design_error}"),
    ])  # fmt: skip
    s.status("Overall result", sm["overall"])
    s.p(sm["sentence"])
    s.note(NOT_APPROVED)


# ------------------------------------------------------------------ document


@dataclass(frozen=True)
class Report:
    pdf: bytes
    pages: int
    overall: str
    sentence: str
    items: int
    fails: int
    max_ratio: float | None


def build_report(doc: Any, options: ReportOptions | None = None) -> bytes:
    """The report PDF of a project document (ProjectFile)."""
    return make_report(doc, options).pdf


def make_report(doc: Any, options: ReportOptions | None = None) -> Report:
    """The report PDF with its page count and overall result."""
    from reportlab.lib.pagesizes import A3, A4, landscape  # type: ignore[import-untyped]
    from reportlab.lib.units import mm  # type: ignore[import-untyped]
    from reportlab.pdfgen.canvas import Canvas  # type: ignore[import-untyped]
    from reportlab.platypus import (  # type: ignore[import-untyped]
        BaseDocTemplate,
        Frame,
        NextPageTemplate,
        PageBreak,
        PageTemplate,
        Paragraph,
    )
    from reportlab.platypus.tableofcontents import TableOfContents  # type: ignore[import-untyped]

    opts = options or ReportOptions()
    pages = [0]
    rd = compute(doc, opts.date)
    units = Units(rd.ctx.units)
    st = styles()
    reg, bold = fonts()
    sm = summarise(rd)
    info = rd.doc.project
    head_l = shape(info.name)
    foot_l = shape(f"Steel Design Pro {rd.engine_version} · Rev. {info.revision} · "
                   f"{rd.ctx.title.date}")  # fmt: skip
    foot_c = shape("Computer output, not approved: for review by the engineer of record")

    class NumberedCanvas(Canvas):  # type: ignore[misc]
        def __init__(self, *args: Any, **kw: Any) -> None:
            super().__init__(*args, **kw)
            self._states: list[dict[str, Any]] = []

        def showPage(self) -> None:
            self._states.append(dict(self.__dict__))
            self._startPage()

        def save(self) -> None:
            n = len(self._states)
            pages[0] = n
            for state in self._states:
                self.__dict__.update(state)
                if self._pageNumber > 1:
                    w = self._pagesize[0]
                    self.setFont(reg, 7.5)
                    self.setFillGray(0.25)
                    self.drawRightString(w - 20 * mm, 10 * mm if w < 700 else 4 * mm,
                                         shape(f"Page {self._pageNumber} of {n}"))  # fmt: skip
                super().showPage()
            super().save()

    def body_page(c: Any, d: Any) -> None:
        w, h = A4
        c.saveState()
        c.setStrokeGray(0.6)
        c.setLineWidth(0.4)
        c.setFont(bold, 8)
        c.drawString(20 * mm, h - 12 * mm, head_l)
        c.setFont(reg, 8)
        c.drawRightString(w - 20 * mm, h - 12 * mm, shape(REPORT_TITLE))
        c.line(20 * mm, h - 14 * mm, w - 20 * mm, h - 14 * mm)
        c.line(20 * mm, 14 * mm, w - 20 * mm, 14 * mm)
        c.setFont(reg, 7.5)
        c.setFillGray(0.25)
        c.drawString(20 * mm, 10 * mm, foot_l)
        c.drawString(20 * mm, 6.5 * mm, foot_c)
        c.restoreState()

    def cover_page(c: Any, d: Any) -> None:
        w, h = A4
        c.saveState()
        c.setFillColorRGB(0.12, 0.23, 0.37)
        c.rect(0, h - 18 * mm, w, 18 * mm, stroke=0, fill=1)
        c.setFillGray(1)
        c.setFont(bold, 12)
        c.drawString(20 * mm, h - 11.5 * mm, "STEEL DESIGN PRO")
        c.restoreState()

    a3 = landscape(A3)

    class Doc(BaseDocTemplate):  # type: ignore[misc]
        def __init__(self, buf: Any) -> None:
            super().__init__(
                buf, pagesize=A4, title=f"{REPORT_TITLE}: {info.name}", author="Steel Design Pro",
                subject=f"Revision {info.revision}", creator="Steel Design Pro",
            )  # fmt: skip
            self._n = 0
            frame = Frame(20 * mm, 18 * mm, A4[0] - 40 * mm, A4[1] - 36 * mm, id="body",
                          leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)  # fmt: skip
            dframe = Frame(0, 0, a3[0], a3[1], id="drawing", leftPadding=0, rightPadding=0,
                           topPadding=0, bottomPadding=0)  # fmt: skip
            self.addPageTemplates([
                PageTemplate("cover", [frame], onPage=cover_page, pagesize=A4),
                PageTemplate("body", [frame], onPage=body_page, pagesize=A4),
                PageTemplate("drawing", [dframe], pagesize=a3),
            ])  # fmt: skip

        def afterFlowable(self, f: Any) -> None:
            if isinstance(f, Paragraph) and f.style.name in ("H1", "H2"):
                level = 0 if f.style.name == "H1" else 1
                text = f.getPlainText()
                self._n += 1
                key = f"h{self._n}"
                self.canv.bookmarkPage(key)
                self.canv.addOutlineEntry(text, key, level=level, closed=level > 0)
                self.notify("TOCEntry", (level, text, self.page, key))

        def handle_documentBegin(self) -> None:
            self._n = 0
            super().handle_documentBegin()

    s = _Story(st, units)
    s.items.append(NextPageTemplate("body"))
    _cover(s, rd, sm)
    s.items.append(PageBreak())
    s.items.append(Paragraph(t("Contents"), st.h3))
    toc = TableOfContents()
    toc.levelStyles = [st.toc1, st.toc2]
    toc.dotsMinLevel = 0
    s.items.append(toc)
    s.items.append(PageBreak())
    _project(s, rd)
    _codes(s, rd)
    _assumptions(s, rd)
    _geometry(s, rd)
    _materials(s, rd)
    _sections(s, rd)
    _loads(s, rd)
    _environmental(s, rd)
    _combinations(s, rd)
    _analysis(s, rd)
    _reactions(s, rd)
    _displacements(s, rd)
    _diagrams(s, rd)
    _design(s, rd)
    _purlins(s, rd)
    _connections(s, rd)
    _dcr(s, rd)
    _deflections(s, rd)
    _drawings(s, rd, opts.include_drawings)
    _limitations(s, rd)
    _summary(s, rd, sm)
    if opts.include_drawings:
        sheets: list[Sheet] = []
        for d in rd.drawings:
            if d.available:
                try:
                    sheets += build_drawing(rd.doc, d.number, rd.ctx.title.date)
                except ValueError as exc:
                    s.note(f"Drawing {d.number} could not be built: {exc}")
        if sheets:
            s.items.append(NextPageTemplate("drawing"))
            for sh in sheets:
                s.items.append(PageBreak())
                s.items.append(s.fl["SheetPage"](sh))
    buf = io.BytesIO()
    Doc(buf).multiBuild(s.items, canvasmaker=NumberedCanvas)
    return Report(
        pdf=buf.getvalue(),
        pages=pages[0],
        overall=sm["overall"],
        sentence=sm["sentence"],
        items=sm["items"],
        fails=sm["fails"],
        max_ratio=sm["max_ratio"],
    )


__all__ = ["PT_PER_MM", "Report", "ReportOptions", "build_report", "make_report", "summarise"]
