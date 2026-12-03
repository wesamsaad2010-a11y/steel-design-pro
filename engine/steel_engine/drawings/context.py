"""Data shared by the drawing builders: title data, grids, member marks,
section properties and weights, all derived from a project document."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

from steel_engine.drawings.sheet import TitleData
from steel_engine.io.schema import ProjectFile
from steel_engine.materials import material_by_id
from steel_engine.model.elements import (
    AiscSection,
    ColdFormedSection,
    EuropeanSection,
    Material,
    Member,
    MemberRole,
    Node,
    SectionDef,
)
from steel_engine.sections.aisc import SectionDatabaseMissing
from steel_engine.sections.properties import SectionProperties
from steel_engine.sections.resolve import SectionNotFound, resolve

TOL = 1.0  # mm, for grouping coordinates

MARK_PREFIX: dict[MemberRole, str] = {
    MemberRole.COLUMN: "C",
    MemberRole.RAFTER: "R",
    MemberRole.BEAM: "B",
    MemberRole.BRACE: "BR",
    MemberRole.EAVE_STRUT: "ES",
    MemberRole.STRUT: "ST",
    MemberRole.TRUSS_CHORD: "TC",
    MemberRole.TRUSS_WEB: "TW",
    MemberRole.OTHER: "M",
}

ROLE_NAME: dict[MemberRole, str] = {
    MemberRole.COLUMN: "Column",
    MemberRole.RAFTER: "Rafter",
    MemberRole.BEAM: "Beam",
    MemberRole.BRACE: "Bracing",
    MemberRole.EAVE_STRUT: "Eave strut",
    MemberRole.STRUT: "Strut",
    MemberRole.TRUSS_CHORD: "Truss chord",
    MemberRole.TRUSS_WEB: "Truss web",
    MemberRole.OTHER: "Member",
}


def _distinct(values: list[float]) -> list[float]:
    out: list[float] = []
    for v in sorted(values):
        if not out or v - out[-1] > TOL:
            out.append(v)
    return out


def grid_letter(i: int) -> str:
    """A, B, ... Z (I and O skipped), then AA, AB, ..."""
    letters = [c for c in "ABCDEFGHJKLMNPQRSTUVWXYZ"]
    if i < len(letters):
        return letters[i]
    return letters[i // len(letters) - 1] + letters[i % len(letters)]


@dataclass(frozen=True)
class Grids:
    xs: list[float]  # across the width: lettered
    ys: list[float]  # along the length: numbered

    def letter(self, x: float) -> str | None:
        for i, v in enumerate(self.xs):
            if abs(v - x) <= TOL:
                return grid_letter(i)
        return None

    def number(self, y: float) -> str | None:
        for i, v in enumerate(self.ys):
            if abs(v - y) <= TOL:
                return str(i + 1)
        return None


@dataclass(frozen=True)
class MarkRow:
    mark: str
    role: MemberRole
    section: str | None
    material: str | None
    length: float
    members: list[int]


@dataclass
class Context:
    doc: ProjectFile
    units: str
    title: TitleData
    nodes: dict[int, Node]
    sections: dict[str, SectionDef]
    props: dict[str, SectionProperties | None]
    grids: Grids
    marks: dict[int, str]
    mark_rows: list[MarkRow]
    warnings: list[str] = field(default_factory=list)

    # ------------------------------------------------------------ geometry
    def ends(self, m: Member) -> tuple[Node, Node]:
        return self.nodes[m.node_i], self.nodes[m.node_j]

    def length(self, m: Member) -> float:
        a, b = self.ends(m)
        return math.dist((a.x, a.y, a.z), (b.x, b.y, b.z))

    @property
    def members(self) -> list[Member]:
        return list(self.doc.model.members)

    @property
    def is_3d(self) -> bool:
        return self.doc.model.plane == "3D" and len(self.grids.ys) > 1

    @property
    def z0(self) -> float:
        return min((n.z for n in self.nodes.values()), default=0.0)

    # ------------------------------------------------------------ names
    def section_name(self, sid: str | None) -> str:
        if sid is None:
            return "NOT ASSIGNED"
        s = self.sections.get(sid)
        if s is None:
            return f"{sid} (missing)"
        return section_label(s)

    def material(self, mid: str | None) -> Material | None:
        if mid is None:
            return None
        found = next((m for m in self.doc.model.materials if m.id == mid), None)
        return found or material_by_id(mid)

    def material_name(self, mid: str | None) -> str:
        m = self.material(mid)
        return m.name if m else (mid or "-")

    def mass_per_m(self, sid: str | None, mid: str | None) -> float | None:
        """kg/m from A × density (None when the section is not resolved)."""
        p = self.props.get(sid) if sid else None
        mat = self.material(mid)
        if p is None or mat is None:
            return None
        return p.A * 1e-6 * mat.density

    def materials_list(self) -> list[str]:
        ids = sorted({m.material for m in self.members if m.material})
        out = []
        for mid in ids:
            mat = self.material(mid)
            if mat is None:
                continue
            out.append(f"{mat.name}: Fy = {mat.Fy:.0f} MPa, Fu = {mat.Fu:.0f} MPa")
        return out


def section_label(s: SectionDef) -> str:
    if isinstance(s, ColdFormedSection):
        if s.name:
            return s.name
        shape = "C" if s.kind == "cf_lipped_c" else "Z"
        return f"{shape}{s.D:g}x{s.B:g}x{s.lip:g}x{s.t:g}"
    if isinstance(s, AiscSection | EuropeanSection):
        return s.designation
    return s.name or f"WI {s.d:g}x{s.bf_top:g}"


def compute_marks(
    members: list[Member], length: dict[int, float]
) -> tuple[dict[int, str], list[MarkRow]]:
    """One mark per distinct (role, section, material, length to 1 mm),
    numbered per role prefix in order of first appearance."""
    order = list(MARK_PREFIX)
    groups: dict[tuple[MemberRole, str | None, str | None, int], list[int]] = {}
    for m in sorted(members, key=lambda m: (order.index(m.role), m.id)):
        key = (m.role, m.section, m.material, round(length[m.id]))
        groups.setdefault(key, []).append(m.id)
    counters: dict[str, int] = {}
    marks: dict[int, str] = {}
    rows: list[MarkRow] = []
    for (role, sec, mat, ln), ids in groups.items():
        prefix = MARK_PREFIX[role]
        counters[prefix] = counters.get(prefix, 0) + 1
        mark = f"{prefix}{counters[prefix]}"
        for i in ids:
            marks[i] = mark
        rows.append(MarkRow(mark, role, sec, mat, float(ln), ids))
    return marks, rows


def build_context(doc: ProjectFile, date: str | None = None) -> Context:
    model = doc.model
    nodes = {n.id: n for n in model.nodes}
    sections = {s.id: s for s in model.sections}
    warnings: list[str] = []
    props: dict[str, SectionProperties | None] = {}
    for sid, s in sections.items():
        try:
            props[sid] = resolve(s)
        except (SectionNotFound, SectionDatabaseMissing, ValueError) as exc:
            props[sid] = None
            warnings.append(f"Section {sid}: {exc}")
    cols = [m for m in model.members if m.role is MemberRole.COLUMN]
    base_pts = []
    for c in cols:
        a, b = nodes[c.node_i], nodes[c.node_j]
        low = a if a.z <= b.z else b
        base_pts.append(low)
    if not base_pts:  # no columns: use the support nodes
        base_pts = [nodes[s.node] for s in model.supports if s.node in nodes]
    grids = Grids(_distinct([p.x for p in base_pts]), _distinct([p.y for p in base_pts]))
    lengths = {
        m.id: math.dist(
            (nodes[m.node_i].x, nodes[m.node_i].y, nodes[m.node_i].z),
            (nodes[m.node_j].x, nodes[m.node_j].y, nodes[m.node_j].z),
        )
        for m in model.members
    }
    marks, rows = compute_marks(list(model.members), lengths)
    info = doc.project
    units = "US" if doc.settings.units.value == "US" else "SI"
    title = TitleData(
        project=info.name,
        client=info.client,
        location=info.location,
        engineer=info.engineer,
        revision=info.revision,
        date=date or info.updated_at.date().isoformat(),
        units=units,
    )
    return Context(doc, units, title, nodes, sections, props, grids, marks, rows, warnings)


def saved(doc: ProjectFile, group: str, key: str) -> dict[str, Any] | None:
    """A saved input block from the settings (purlins / connections)."""
    block = getattr(doc.settings, group).get(key)
    return block if isinstance(block, dict) and block else None
