"""Parametric geometry templates.

Templates only generate geometry (nodes, members, supports, member roles and
section/material assignments). They do no engineering checks; that is the job
of later phases. Global axes: X across the building width, Y along the
building length (frame lines), Z vertical up. Units: mm, degrees.
"""

from __future__ import annotations

import itertools
import math
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from steel_engine.model.elements import (
    EndRelease,
    Member,
    MemberRole,
    Node,
    Support,
    fixed,
    pinned,
)

PINNED_ENDS = EndRelease(my=True, mz=True)
PINNED_ENDS_T = EndRelease(torsion=True, my=True, mz=True)


class _Params(BaseModel):
    model_config = ConfigDict(extra="forbid")


class GeneratedModel(BaseModel):
    plane: Literal["3D", "XZ"]
    nodes: list[Node]
    members: list[Member]
    supports: list[Support]
    summary: dict[str, float | int | str]


class _Builder:
    """Collects nodes and members, merging coincident nodes (1e-6 mm)."""

    def __init__(self) -> None:
        self.nodes: list[Node] = []
        self.members: list[Member] = []
        self.supports: list[Support] = []
        self._index: dict[tuple[float, float, float], int] = {}

    def node(self, x: float, y: float, z: float) -> int:
        key = (round(x, 6), round(y, 6), round(z, 6))
        if key not in self._index:
            nid = len(self.nodes) + 1
            self.nodes.append(Node(id=nid, x=key[0], y=key[1], z=key[2]))
            self._index[key] = nid
        return self._index[key]

    def member(
        self,
        i: int,
        j: int,
        role: MemberRole,
        section: str | None,
        material: str | None,
        group: str,
        element: Literal["frame", "truss"] = "frame",
        pinned_ends: bool = False,
    ) -> None:
        self.members.append(
            Member(
                id=len(self.members) + 1,
                node_i=i,
                node_j=j,
                role=role,
                section=section,
                material=material,
                element=element,
                release_i=PINNED_ENDS if pinned_ends else EndRelease(),
                release_j=PINNED_ENDS_T if pinned_ends else EndRelease(),
                group=group,
                label=f"{group}-{len(self.members) + 1}",
            )
        )

    def result(
        self, plane: Literal["3D", "XZ"], summary: dict[str, float | int | str]
    ) -> GeneratedModel:
        return GeneratedModel(
            plane=plane,
            nodes=self.nodes,
            members=self.members,
            supports=self.supports,
            summary=summary,
        )


# --------------------------------------------------------------------------- frames


class FrameBuildingParams(_Params):
    roof: Literal["gable", "mono_slope", "flat"] = "gable"
    width: float = Field(gt=0, le=200_000, description="Total building width (X), mm")
    length: float = Field(default=0, ge=0, le=1_000_000, description="Building length (Y), mm")
    bays: int = Field(default=1, ge=1, le=100, description="Number of bays along the length")
    spans: list[float] | None = Field(
        default=None, description="Span widths across X (mm). None = one span of full width"
    )
    eave_height: float = Field(gt=0, le=50_000, description="Eave height (low eave for mono-slope)")
    ridge_height: float | None = Field(
        default=None, gt=0, le=60_000, description="Ridge height (high eave for mono-slope)"
    )
    ridge_x: float | None = Field(default=None, description="Ridge position from left (gable)")
    base: Literal["pinned", "fixed"] = "pinned"
    single_frame: bool = Field(default=False, description="Generate one 2D frame (XZ plane)")
    bracing_bays: list[int] = Field(
        default_factory=list, description="Bays (1-based) with roof and side-wall X-bracing"
    )
    material: str | None = "A992"
    column_section: str | None = None
    rafter_section: str | None = None
    brace_section: str | None = None
    strut_section: str | None = None

    @model_validator(mode="after")
    def _check(self) -> FrameBuildingParams:
        spans = self.span_list()
        if any(s <= 0 for s in spans):
            raise ValueError("All spans must be positive")
        if not math.isclose(sum(spans), self.width, rel_tol=0, abs_tol=0.5):
            raise ValueError(f"Spans add up to {sum(spans):g} mm, not the width {self.width:g} mm")
        if self.roof in ("gable", "mono_slope") and (
            self.ridge_height is None or self.ridge_height <= self.eave_height
        ):
            raise ValueError("Ridge (high side) height must be greater than the eave height")
        if self.roof == "gable":
            rx = self.ridge_position()
            if not 0 < rx < self.width:
                raise ValueError("Ridge position must be inside the building width")
        if not self.single_frame:
            if self.length <= 0:
                raise ValueError(
                    "Building length is required unless a single 2D frame is generated"
                )
            bad = [b for b in self.bracing_bays if not 1 <= b <= self.bays]
            if bad:
                raise ValueError(f"Bracing bays out of range 1..{self.bays}: {bad}")
        return self

    def span_list(self) -> list[float]:
        return list(self.spans) if self.spans else [self.width]

    def ridge_position(self) -> float:
        return self.ridge_x if self.ridge_x is not None else self.width / 2

    def roof_z(self, x: float) -> float:
        e, w = self.eave_height, self.width
        if self.roof == "flat":
            return e
        r = self.ridge_height or e
        if self.roof == "mono_slope":
            return e + (r - e) * x / w
        rx = self.ridge_position()
        return e + (r - e) * (x / rx if x <= rx else (w - x) / (w - rx))


def frame_building(p: FrameBuildingParams) -> GeneratedModel:
    b = _Builder()
    col_x = [0.0]
    for s in p.span_list():
        col_x.append(col_x[-1] + s)
    col_x[-1] = p.width
    roof_x = sorted(set(col_x) | ({p.ridge_position()} if p.roof == "gable" else set()))

    n_frames = 1 if p.single_frame else p.bays + 1
    spacing = 0.0 if p.single_frame else p.length / p.bays
    frame_y = [k * spacing for k in range(n_frames)]

    roof_nodes: list[list[int]] = []  # per frame, node ids along roof_x
    for k, y in enumerate(frame_y):
        group = f"F{k + 1}"
        tops = {}
        for x in col_x:
            base = b.node(x, y, 0.0)
            top = b.node(x, y, p.roof_z(x))
            tops[x] = top
            b.supports.append(fixed(base) if p.base == "fixed" else pinned(base))
            b.member(base, top, MemberRole.COLUMN, p.column_section, p.material, group)
        line = [tops.get(x) or b.node(x, y, p.roof_z(x)) for x in roof_x]
        for a, c in itertools.pairwise(line):
            b.member(a, c, MemberRole.RAFTER, p.rafter_section, p.material, group)
        roof_nodes.append(line)

    if not p.single_frame:
        # Longitudinal members along every roof node line (eave struts at the eaves).
        for idx, x in enumerate(roof_x):
            role = MemberRole.EAVE_STRUT if x in (0.0, p.width) else MemberRole.STRUT
            for k in range(p.bays):
                b.member(
                    roof_nodes[k][idx],
                    roof_nodes[k + 1][idx],
                    role,
                    p.strut_section,
                    p.material,
                    "EAVE" if role is MemberRole.EAVE_STRUT else "STRUT",
                    pinned_ends=True,
                )
        for bay in sorted(set(p.bracing_bays)):
            k = bay - 1
            y0, y1 = frame_y[k], frame_y[k + 1]
            for x in (0.0, p.width):  # side walls
                for ya, yb in ((y0, y1), (y1, y0)):
                    b.member(
                        b.node(x, ya, 0.0),
                        b.node(x, yb, p.roof_z(x)),
                        MemberRole.BRACE,
                        p.brace_section,
                        p.material,
                        f"WB{bay}",
                        element="truss",
                        pinned_ends=True,
                    )
            for idx in range(len(roof_x) - 1):  # roof, one X per rafter segment
                a0, a1 = roof_nodes[k][idx], roof_nodes[k][idx + 1]
                c0, c1 = roof_nodes[k + 1][idx], roof_nodes[k + 1][idx + 1]
                for i, j in ((a0, c1), (a1, c0)):
                    b.member(
                        i,
                        j,
                        MemberRole.BRACE,
                        p.brace_section,
                        p.material,
                        f"RB{bay}",
                        element="truss",
                        pinned_ends=True,
                    )

    summary: dict[str, float | int | str] = {
        "frames": n_frames,
        "frame_spacing_mm": spacing,
        "spans": len(p.span_list()),
        "eave_height_mm": p.eave_height,
        "ridge_height_mm": p.roof_z(p.ridge_position())
        if p.roof == "gable"
        else (p.ridge_height or p.eave_height),
    }
    if p.roof == "gable":
        rx, rise = p.ridge_position(), (p.ridge_height or 0) - p.eave_height
        summary["roof_slope_left_deg"] = math.degrees(math.atan2(rise, rx))
        summary["roof_slope_right_deg"] = math.degrees(math.atan2(rise, p.width - rx))
    elif p.roof == "mono_slope":
        summary["roof_slope_deg"] = math.degrees(
            math.atan2((p.ridge_height or 0) - p.eave_height, p.width)
        )
    return b.result("XZ" if p.single_frame else "3D", summary)


# --------------------------------------------------------------------------- canopy


class CanopyParams(_Params):
    """Single-column canopy (parking shade, carport, cantilever canopy)."""

    column_height: float = Field(gt=0, le=20_000, description="Height of column top, mm")
    cantilever_left: float = Field(default=0, ge=0, le=20_000)
    cantilever_right: float = Field(gt=0, le=20_000)
    slope: float = Field(default=0.0, ge=-1, le=1, description="Roof rise per unit run toward +X")
    length: float = Field(default=0, ge=0, le=500_000)
    bays: int = Field(default=1, ge=1, le=100)
    single_frame: bool = False
    base: Literal["pinned", "fixed"] = "fixed"
    material: str | None = "A992"
    column_section: str | None = None
    rafter_section: str | None = None
    strut_section: str | None = None

    @model_validator(mode="after")
    def _check(self) -> CanopyParams:
        if not self.single_frame and self.length <= 0:
            raise ValueError("Canopy length is required unless a single 2D frame is generated")
        tip = self.column_height - self.slope * self.cantilever_left
        if tip <= 0:
            raise ValueError("Roof slope puts the left tip below ground")
        return self


def canopy(p: CanopyParams) -> GeneratedModel:
    b = _Builder()
    n_frames = 1 if p.single_frame else p.bays + 1
    spacing = 0.0 if p.single_frame else p.length / p.bays
    xs = ([-p.cantilever_left] if p.cantilever_left > 0 else []) + [0.0, p.cantilever_right]
    lines: list[list[int]] = []
    for k in range(n_frames):
        y, group = k * spacing, f"F{k + 1}"
        base = b.node(0.0, y, 0.0)
        top = b.node(0.0, y, p.column_height)
        b.supports.append(fixed(base) if p.base == "fixed" else pinned(base))
        b.member(base, top, MemberRole.COLUMN, p.column_section, p.material, group)
        line = [b.node(x, y, p.column_height + p.slope * x) for x in xs]
        for a, c in itertools.pairwise(line):
            b.member(a, c, MemberRole.RAFTER, p.rafter_section, p.material, group)
        lines.append(line)
    if not p.single_frame:
        for idx in range(len(xs)):
            for k in range(p.bays):
                b.member(
                    lines[k][idx],
                    lines[k + 1][idx],
                    MemberRole.STRUT,
                    p.strut_section,
                    p.material,
                    "STRUT",
                    pinned_ends=True,
                )
    summary: dict[str, float | int | str] = {
        "frames": n_frames,
        "frame_spacing_mm": spacing,
        "roof_slope_deg": math.degrees(math.atan(p.slope)),
    }
    return b.result("XZ" if p.single_frame else "3D", summary)


# --------------------------------------------------------------------------- truss


class TrussParams(_Params):
    """Parallel-chord plane truss in the XZ plane, pin + roller supported."""

    pattern: Literal["pratt", "howe", "warren"] = "pratt"
    span: float = Field(gt=0, le=150_000)
    depth: float = Field(gt=0, le=20_000)
    panels: int = Field(ge=2, le=60)
    material: str | None = "A992"
    chord_section: str | None = None
    web_section: str | None = None

    @model_validator(mode="after")
    def _check(self) -> TrussParams:
        if self.pattern in ("pratt", "howe") and self.panels % 2:
            raise ValueError("Pratt and Howe trusses need an even number of panels")
        return self


def truss(p: TrussParams) -> GeneratedModel:
    b = _Builder()
    dx = p.span / p.panels

    def chord(i: int, j: int) -> None:
        b.member(i, j, MemberRole.TRUSS_CHORD, p.chord_section, p.material, "CH", "truss", True)

    def web(i: int, j: int) -> None:
        b.member(i, j, MemberRole.TRUSS_WEB, p.web_section, p.material, "WEB", "truss", True)

    bot = [b.node(i * dx, 0.0, 0.0) for i in range(p.panels + 1)]
    for i in range(p.panels):
        chord(bot[i], bot[i + 1])
    if p.pattern == "warren":
        # Top joints at mid-panel; diagonals alternate; no verticals.
        top = [b.node((i + 0.5) * dx, 0.0, p.depth) for i in range(p.panels)]
        for i in range(p.panels - 1):
            chord(top[i], top[i + 1])
        for i in range(p.panels):
            web(bot[i], top[i])
            web(top[i], bot[i + 1])
    else:
        top = [b.node(i * dx, 0.0, p.depth) for i in range(p.panels + 1)]
        for i in range(p.panels):
            chord(top[i], top[i + 1])
        for i in range(p.panels + 1):
            web(bot[i], top[i])
        half = p.panels // 2
        for i in range(p.panels):
            left_half = i < half
            if p.pattern == "pratt":  # diagonals slope down toward mid-span
                web(top[i], bot[i + 1]) if left_half else web(bot[i], top[i + 1])
            else:  # howe: diagonals slope up toward mid-span
                web(bot[i], top[i + 1]) if left_half else web(top[i], bot[i + 1])
    b.supports.append(Support(node=bot[0], ux=True, uy=True, uz=True))
    b.supports.append(Support(node=bot[-1], ux=False, uy=True, uz=True))
    return b.result("XZ", {"panels": p.panels, "panel_length_mm": dx})
