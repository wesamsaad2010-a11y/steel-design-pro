"""The drawing set of a project: which drawings can be produced, why the
others cannot, and building them by number."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from steel_engine.drawings import details, ga
from steel_engine.drawings.context import Context, build_context
from steel_engine.drawings.core import Sheet
from steel_engine.io.schema import ProjectFile
from steel_engine.model.elements import MemberRole


class DrawingError(ValueError):
    pass


@dataclass(frozen=True)
class DrawingInfo:
    number: str
    title: str
    kind: str  # "ga" | "schedule" | "detail"
    available: bool
    reason: str = ""


def _has(ctx: Context, role: MemberRole) -> bool:
    return any(m.role is role for m in ctx.members)


def _need_model(ctx: Context) -> str:
    if not ctx.members:
        return "The model has no members yet."
    return ""


def _ga01(ctx: Context) -> str:
    if r := _need_model(ctx):
        return r
    if not ctx.is_3d:
        return "Needs a 3D building model (this model is a single 2D frame)."
    if not _has(ctx, MemberRole.COLUMN):
        return "The model has no columns."
    return ""


def _ga02(ctx: Context) -> str:
    if r := _ga01(ctx):
        return r
    if not any(ga._is_roof(ctx, m) for m in ctx.members):
        return "The model has no roof members."
    return ""


def _ga03(ctx: Context) -> str:
    if r := _ga01(ctx):
        return r
    if len(ctx.grids.xs) < 2 or not ga._wall_members(ctx, ctx.grids.xs[0]):
        return "No side-wall members found on the outer column lines."
    return ""


def _ga04(ctx: Context) -> str:
    if r := _need_model(ctx):
        return r
    members, _ = ga._frame_members(ctx)
    if not members:
        return "No members found in the first frame plane."
    return ""


def _sched(ctx: Context) -> str:
    return _need_model(ctx)


@dataclass(frozen=True)
class _Entry:
    number: str
    title: str
    kind: str
    check: Callable[[Context], str]
    build: Callable[[Context], list[Sheet]]


def _one(fn: Callable[[Context], Sheet]) -> Callable[[Context], list[Sheet]]:
    return lambda ctx: [fn(ctx)]


ENTRIES: tuple[_Entry, ...] = (
    _Entry("GA-01", "Column and anchor rod layout", "ga", _ga01, _one(ga.column_layout)),
    _Entry("GA-02", "Roof framing plan", "ga", _ga02, _one(ga.roof_plan)),
    _Entry("GA-03", "Side wall elevations", "ga", _ga03, _one(ga.wall_elevations)),
    _Entry("GA-04", "Typical frame section", "ga", _ga04, _one(ga.frame_section)),
    _Entry("GA-05", "Member and section schedules", "schedule", _sched, ga.schedules),
    *(_Entry(d.number, d.title, "detail", d.check, _one(d.build)) for d in details.DETAILS),
)


def catalogue(doc: ProjectFile) -> list[DrawingInfo]:
    ctx = build_context(doc)
    out = []
    for e in ENTRIES:
        reason = e.check(ctx)
        out.append(DrawingInfo(e.number, e.title, e.kind, not reason, reason))
    return out


def build(doc: ProjectFile, number: str, date: str | None = None) -> list[Sheet]:
    """The sheets of one drawing (a schedule may run to several sheets)."""
    ctx = build_context(doc, date)
    entry = next((e for e in ENTRIES if e.number == number), None)
    if entry is None:
        raise DrawingError(f"Unknown drawing {number!r}")
    reason = entry.check(ctx)
    if reason:
        raise DrawingError(f"{number} is not available: {reason}")
    return entry.build(ctx)


def build_all(doc: ProjectFile, date: str | None = None) -> list[Sheet]:
    ctx = build_context(doc, date)
    sheets: list[Sheet] = []
    for e in ENTRIES:
        if not e.check(ctx):
            sheets += e.build(ctx)
    return sheets
