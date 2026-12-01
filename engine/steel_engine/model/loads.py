"""Load cases, loads and load combinations stored in the project file (schema 1.2.0).

Units: N, mm, N/mm for distributed loads, N*mm for moments. Load types follow
the symbols of ASCE 7-22 Section 2.2 so that combinations can be generated
from them (see steel_engine.loads.combinations).
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LoadType(str, Enum):
    """ASCE 7-22 Section 2.2 load symbols used in the combinations."""

    DEAD = "D"
    LIVE = "L"
    ROOF_LIVE = "Lr"
    SNOW = "S"
    RAIN = "R"
    WIND = "W"
    SEISMIC = "E"  # horizontal seismic load effect Eh (rho * QE); Ev is derived


class NodalLoad(_Strict):
    node: int = Field(ge=1)
    fx: float = 0.0
    fy: float = 0.0
    fz: float = 0.0
    mx: float = 0.0
    my: float = 0.0
    mz: float = 0.0


class MemberLoad(_Strict):
    """Load on a member.

    ``direction``: GX/GY/GZ global axes or LX/LY/LZ member local axes.
    ``projected``: for global loads on inclined members, the intensity is per
    unit length of the projection perpendicular to the load direction (e.g.
    roof live load per horizontal metre) rather than per member length.
    Positions ``x1``, ``x2`` and ``x`` are fractions of the member length from
    node i.
    """

    member: int = Field(ge=1)
    kind: Literal["uniform", "point"] = "uniform"
    direction: Literal["GX", "GY", "GZ", "LX", "LY", "LZ"] = "GZ"
    projected: bool = False
    w1: float = Field(default=0.0, description="Intensity at x1, N/mm")
    w2: float | None = Field(default=None, description="Intensity at x2 (None = w1), N/mm")
    x1: float = Field(default=0.0, ge=0, le=1)
    x2: float = Field(default=1.0, ge=0, le=1)
    p: float = Field(default=0.0, description="Point load, N")
    x: float = Field(default=0.5, ge=0, le=1)

    @model_validator(mode="after")
    def _check(self) -> MemberLoad:
        if self.kind == "uniform" and self.x2 <= self.x1:
            raise ValueError(f"Member {self.member}: load end x2 must be after start x1")
        return self


class LoadCase(_Strict):
    id: str = Field(min_length=1, max_length=20, pattern=r"^[A-Za-z0-9_.+-]+$")
    name: str = Field(default="", max_length=100)
    type: LoadType
    self_weight: bool = Field(
        default=False, description="Include member self-weight (dead load cases only)"
    )
    nodal_loads: list[NodalLoad] = Field(default_factory=list)
    member_loads: list[MemberLoad] = Field(default_factory=list)
    generated_by: dict[str, Any] | None = Field(
        default=None, description="Generator name and inputs, for traceability and regeneration"
    )
    status: Literal["VALIDATED", "NOT_VALIDATED"] = "VALIDATED"
    notes: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _check(self) -> LoadCase:
        if self.self_weight and self.type != LoadType.DEAD:
            raise ValueError(f"Load case {self.id}: self-weight belongs to a dead load case")
        return self


class Combination(_Strict):
    id: str = Field(min_length=1, max_length=40)
    name: str = Field(default="", max_length=200)
    method: Literal["LRFD", "ASD"]
    factors: dict[str, float] = Field(description="Load case id -> factor")
    clause: str = Field(default="", max_length=60, description="ASCE 7-22 source, e.g. 2.3.1(2)")
    generated: bool = True
    status: Literal["VALIDATED", "NOT_VALIDATED"] = "VALIDATED"

    @model_validator(mode="after")
    def _check(self) -> Combination:
        if not self.factors:
            raise ValueError(f"Combination {self.id} has no load cases")
        return self
