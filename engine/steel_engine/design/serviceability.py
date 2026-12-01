"""Serviceability checks against limits set for the project.

AISC 360-22 Chapter L and ASCE 7-22 do not set numerical deflection or drift
limits for these structures; the limits are project criteria entered by the
user (defaults below are only starting values and are labelled as such).

* Vertical deflection of beams, rafters and truss chords: the largest global
  vertical displacement along the member under each L, Lr and S load case,
  against member length / ``vertical_ratio`` (conservative for a gable
  rafter, whose span is longer than the member).
* Lateral drift of columns: the horizontal displacement of the top relative
  to the bottom under each W case times ``wind_factor`` (W cases are at
  strength level), against column height / ``drift_ratio``.

First-order analysis with nominal (unreduced) stiffness, load cases alone.
"""

from __future__ import annotations

from typing import Any, Literal

import numpy as np
from pydantic import BaseModel, Field

from steel_engine.analysis.linear import Solver, build, case_loading, set_stations
from steel_engine.io.schema import ModelData
from steel_engine.model.loads import LoadType


class ServiceabilityLimits(BaseModel):
    vertical_ratio: float = Field(default=180, gt=0, description="Limit L / ratio")
    drift_ratio: float = Field(default=100, gt=0, description="Limit H / ratio")
    wind_factor: float = Field(
        default=1.0, gt=0, le=1.0, description="Factor on W cases for serviceability"
    )

    @classmethod
    def from_settings(cls, settings: dict[str, Any]) -> ServiceabilityLimits:
        keys = cls.model_fields.keys()
        return cls.model_validate({k: v for k, v in settings.items() if k in keys})


class DeflectionCheck(BaseModel):
    member: int
    kind: Literal["vertical", "drift"]
    case: str
    value: float = Field(description="Displacement, mm")
    limit: float = Field(description="Allowed displacement, mm")
    ratio: float
    status: Literal["PASS", "FAIL"]


_VERTICAL_ROLES = {"beam", "rafter", "truss_chord"}
_GRAVITY = {LoadType.LIVE, LoadType.ROOF_LIVE, LoadType.SNOW}


def check_serviceability(model: ModelData, limits: ServiceabilityLimits) -> list[DeflectionCheck]:
    sm = build(model)
    cases = [c for c in model.load_cases if c.type in _GRAVITY or c.type == LoadType.WIND]
    if not cases:
        return []
    loadings = [case_loading(sm, c) for c in cases]
    set_stations(sm, loadings)
    solver = Solver(sm)
    results = solver.solve_all(loadings)
    roles = {m.id: m.role.value for m in model.members}
    out: list[DeflectionCheck] = []
    worst: dict[tuple[int, str], DeflectionCheck] = {}
    for case, res in zip(cases, results, strict=True):
        u = res.u.reshape(-1, 6)
        for k, mp in enumerate(sm.members):
            role = roles[mp.id]
            if case.type in _GRAVITY and role in _VERTICAL_ROLES:
                d = np.asarray(res.deflection[k])  # local u, v, w
                uz = np.abs(d @ mp.r[:, 2])  # global Z component
                value = float(np.max(uz))
                limit = mp.length / limits.vertical_ratio
                kind: Literal["vertical", "drift"] = "vertical"
            elif case.type == LoadType.WIND and role == "column":
                rel = (u[mp.j, :2] - u[mp.i, :2]) * limits.wind_factor
                value = float(np.hypot(*rel))
                height = abs(sm.coords[mp.j, 2] - sm.coords[mp.i, 2]) or mp.length
                limit = height / limits.drift_ratio
                kind = "drift"
            else:
                continue
            chk = DeflectionCheck(
                member=mp.id,
                kind=kind,
                case=case.id,
                value=float(f"{value:.4g}"),
                limit=float(f"{limit:.4g}"),
                ratio=float(f"{value / limit:.4g}"),
                status="PASS" if value <= limit * (1 + 1e-9) else "FAIL",
            )
            key = (mp.id, kind)
            if key not in worst or chk.ratio > worst[key].ratio:
                worst[key] = chk
    out = sorted(worst.values(), key=lambda c: (c.member, c.kind))
    return out
