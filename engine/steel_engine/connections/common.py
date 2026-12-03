"""Shared input and result types for connection design. Units: N, mm, MPa."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

from steel_engine.connections.chapter_j import Method, Strength
from steel_engine.materials import material_by_id
from steel_engine.model.elements import Material


class ConnectionError(ValueError):
    """Invalid connection input (reported as HTTP 422)."""


class StrictInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ConnectionCheck(BaseModel):
    name: str
    clause: str
    limit_state: str
    demand: float
    capacity: float
    ratio: float
    details: dict[str, float] = {}


class ConnectionResult(BaseModel):
    """PASS / FAIL when every limit state is checked; INCOMPLETE when any
    required limit state is not implemented (listed in not_checked)."""

    connection: str
    status: Literal["PASS", "FAIL", "INCOMPLETE"]
    label: str
    ratio: float | None
    governing: str | None
    checks: list[ConnectionCheck]
    not_checked: list[str]
    warnings: list[str]
    notes: list[str]
    geometry: dict[str, float] = {}


def material(material_id: str) -> Material:
    m = material_by_id(material_id)
    if m is None:
        raise ConnectionError(f"Unknown material {material_id!r}")
    return m


def check(
    name: str, demand: float, s: Strength, method: Method, extra: dict[str, float] | None = None
) -> ConnectionCheck:
    cap = s.available(method)
    return ConnectionCheck(
        name=name,
        clause=s.clause,
        limit_state=s.limit_state,
        demand=abs(demand),
        capacity=cap,
        ratio=abs(demand) / cap if cap > 0 else float("inf"),
        details={**s.details, **(extra or {})},
    )


def result(
    connection: str,
    method: Method,
    checks: list[ConnectionCheck],
    warnings: list[str],
    notes: list[str],
    not_checked: list[str] | None = None,
    geometry: dict[str, float] | None = None,
    label: str | None = None,
) -> ConnectionResult:
    gov = max(checks, key=lambda c: c.ratio) if checks else None
    missing = not_checked or []
    if gov is not None and gov.ratio > 1 + 1e-6:
        status: Literal["PASS", "FAIL", "INCOMPLETE"] = "FAIL"
    elif missing:
        status = "INCOMPLETE"
    else:
        status = "PASS"
    return ConnectionResult(
        connection=connection,
        status=status,
        label=label or f"AISC 360-22 Chapter J, {method}",
        ratio=gov.ratio if gov else None,
        governing=gov.name if gov else None,
        checks=checks,
        not_checked=missing,
        warnings=warnings,
        notes=notes,
        geometry=geometry or {},
    )
