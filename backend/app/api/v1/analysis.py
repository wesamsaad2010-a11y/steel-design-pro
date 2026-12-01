"""Phase 4 endpoint: structural analysis of a project model."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from steel_engine.analysis.linear import AnalysisError
from steel_engine.analysis.run import AnalysisResults, run_analysis
from steel_engine.io.schema import ModelData

router = APIRouter(prefix="/api/v1/analysis", tags=["analysis"])


class AnalysisIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model: ModelData
    second_order: bool = Field(
        default=False,
        description="Solve each combination with P-Delta and P-delta (geometric stiffness)",
    )
    segments: int = Field(default=4, ge=1, le=10, description="Sub-elements per frame member")


@router.post("/run", response_model=AnalysisResults)
def run(body: AnalysisIn) -> AnalysisResults:
    try:
        return run_analysis(body.model, second_order=body.second_order, segments=body.segments)
    except AnalysisError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
