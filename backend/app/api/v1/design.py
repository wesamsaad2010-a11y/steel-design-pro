"""Phase 5 endpoint: member design to AISC 360-22 (Direct Analysis Method)."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from steel_engine.analysis.linear import AnalysisError
from steel_engine.design.members import DesignError, DesignResults, run_design
from steel_engine.design.serviceability import ServiceabilityLimits
from steel_engine.io.schema import ModelData

router = APIRouter(prefix="/api/v1/design", tags=["design"])


class DesignIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model: ModelData
    method: Literal["LRFD", "ASD"] = Field(description="The project's design method")
    limits: ServiceabilityLimits = Field(default_factory=ServiceabilityLimits)


@router.post("/run", response_model=DesignResults)
def run(body: DesignIn) -> DesignResults:
    try:
        return run_design(body.model, body.method, limits=body.limits)
    except (AnalysisError, DesignError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
