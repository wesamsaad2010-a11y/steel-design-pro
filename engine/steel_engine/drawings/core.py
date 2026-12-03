"""Vector drawing model shared by every drawing and every export format.

All coordinates are paper millimetres, origin at the lower-left corner of the
sheet, y upwards. Views place model geometry (mm) on the sheet at a standard
scale through :class:`ViewFrame`.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Literal

Anchor = Literal["start", "middle", "end"]
LineType = Literal["continuous", "dashed", "center", "phantom"]


@dataclass(frozen=True)
class Layer:
    name: str
    color: tuple[int, int, int]  # RGB for SVG/PDF/PNG
    aci: int  # AutoCAD colour index for DXF
    weight: float  # line weight, mm (ISO 128 series)
    linetype: LineType = "continuous"


# Layer organisation (names follow a discipline-prefix convention, S- = structural)
LAYERS: dict[str, Layer] = {
    lay.name: lay
    for lay in (
        Layer("S-BORDER", (0, 0, 0), 7, 0.70),
        Layer("S-TITLE", (0, 0, 0), 7, 0.35),
        Layer("S-TITLE-TEXT", (0, 0, 0), 7, 0.25),
        Layer("S-GRID", (150, 0, 0), 1, 0.18, "center"),
        Layer("S-GRID-TEXT", (150, 0, 0), 1, 0.25),
        Layer("S-MEMBER", (0, 0, 0), 7, 0.50),
        Layer("S-SECONDARY", (0, 70, 140), 5, 0.35),
        Layer("S-BRACING", (0, 110, 0), 3, 0.25),
        Layer("S-PURLIN", (90, 90, 90), 8, 0.18, "dashed"),
        Layer("S-PLATE", (0, 0, 0), 7, 0.50),
        Layer("S-BOLT", (0, 0, 0), 7, 0.25),
        Layer("S-WELD", (160, 80, 0), 30, 0.25),
        Layer("S-HIDDEN", (90, 90, 90), 8, 0.18, "dashed"),
        Layer("S-CENTER", (90, 90, 90), 8, 0.18, "center"),
        Layer("S-DIM", (0, 0, 0), 7, 0.18),
        Layer("S-ANNO", (0, 0, 0), 7, 0.25),
        Layer("S-MARK", (0, 0, 160), 5, 0.25),
        Layer("S-TABLE", (0, 0, 0), 7, 0.25),
        Layer("S-SUPPORT", (0, 0, 0), 7, 0.35),
    )
}

# dash patterns (mm on paper) for the line types
DASHES: dict[LineType, tuple[float, ...]] = {
    "continuous": (),
    "dashed": (3.0, 1.5),
    "center": (8.0, 1.5, 1.5, 1.5),
    "phantom": (8.0, 1.5, 1.5, 1.5, 1.5, 1.5),
}


@dataclass(frozen=True)
class Line:
    x1: float
    y1: float
    x2: float
    y2: float
    layer: str


@dataclass(frozen=True)
class Polyline:
    points: tuple[tuple[float, float], ...]
    layer: str
    closed: bool = False
    fill: bool = False  # solid fill in the layer colour


@dataclass(frozen=True)
class Circle:
    cx: float
    cy: float
    r: float
    layer: str
    fill: bool = False


@dataclass(frozen=True)
class Text:
    x: float
    y: float
    text: str
    height: float
    layer: str = "S-ANNO"
    anchor: Anchor = "start"
    rotation: float = 0.0  # degrees, counter-clockwise
    bold: bool = False


Entity = Line | Polyline | Circle | Text


@dataclass
class Sheet:
    """One drawing sheet: size, entities and the data of its title block."""

    number: str
    title: str
    width: float = 420.0  # A3 landscape
    height: float = 297.0
    entities: list[Entity] = field(default_factory=list)
    scales: list[str] = field(default_factory=list)

    def add(self, *items: Entity) -> None:
        self.entities.extend(items)

    def line(self, x1: float, y1: float, x2: float, y2: float, layer: str) -> None:
        self.entities.append(Line(x1, y1, x2, y2, layer))

    def rect(self, x: float, y: float, w: float, h: float, layer: str, fill: bool = False) -> None:
        self.entities.append(
            Polyline(((x, y), (x + w, y), (x + w, y + h), (x, y + h)), layer, True, fill)
        )

    def text(
        self,
        x: float,
        y: float,
        s: str,
        h: float = 2.5,
        layer: str = "S-ANNO",
        anchor: Anchor = "start",
        rotation: float = 0.0,
        bold: bool = False,
    ) -> None:
        self.entities.append(Text(x, y, s, h, layer, anchor, rotation, bold))

    def layers_used(self) -> list[str]:
        return sorted({e.layer for e in self.entities})


# ------------------------------------------------------------------ views

STANDARD_SCALES = (1, 2, 5, 10, 20, 25, 50, 75, 100, 125, 150, 200, 250, 300, 400, 500, 750, 1000)


@dataclass(frozen=True)
class ViewFrame:
    """Maps model coordinates (mm, any 2D projection) to paper mm at 1:scale."""

    scale: int
    ox: float  # paper position of the model origin
    oy: float

    def p(self, u: float, v: float) -> tuple[float, float]:
        return self.ox + u / self.scale, self.oy + v / self.scale

    def length(self, model_mm: float) -> float:
        return model_mm / self.scale


def fit_view(
    umin: float,
    vmin: float,
    umax: float,
    vmax: float,
    box: tuple[float, float, float, float],
    margin: float = 12.0,
) -> ViewFrame:
    """Largest standard scale for which the model extents fit in the paper
    box (x, y, w, h) less a margin for dimensions and labels; centred."""
    x, y, w, h = box
    du, dv = max(umax - umin, 1.0), max(vmax - vmin, 1.0)
    aw, ah = max(w - 2 * margin, 1.0), max(h - 2 * margin, 1.0)
    need = max(du / aw, dv / ah)
    scale = next((s for s in STANDARD_SCALES if s >= need), STANDARD_SCALES[-1])
    if scale < need:
        scale = math.ceil(need / 100) * 100
    ox = x + w / 2 - (umin + du / 2) / scale
    oy = y + h / 2 - (vmin + dv / 2) / scale
    return ViewFrame(scale, ox, oy)


# ------------------------------------------------------------------ text helpers


def fmt_length(mm: float, units: str) -> str:
    """Dimension text: whole millimetres (SI) or feet-inches to 1/16 in. (US)."""
    if units != "US":
        return f"{round(mm):d}"
    total = round(mm / 25.4 * 16) / 16
    feet = int(total // 12)
    inches = total - feet * 12
    whole = int(inches)
    frac = round((inches - whole) * 16)
    if frac == 16:
        whole, frac = whole + 1, 0
    if whole == 12:
        feet, whole = feet + 1, 0
    frac_s = ""
    if frac:
        g = math.gcd(frac, 16)
        frac_s = f" {frac // g}/{16 // g}"
    return f"{feet}'-{whole}{frac_s}\"" if feet else f'{whole}{frac_s}"'


def text_width(s: str, h: float) -> float:
    """Approximate width of a string in a sans-serif font (for layout only)."""
    return 0.66 * h * len(s)
