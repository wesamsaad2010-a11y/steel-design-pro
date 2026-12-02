"""Phase 5 endpoints: cold-formed purlins and girts (AISI S100-16) with
ASCE 7-22 Chapter 30 components-and-cladding wind pressures."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from steel_engine.coldformed.purlin import PurlinError, PurlinInput, PurlinResult, design_purlin
from steel_engine.loads.wind import Enclosure, Exposure, WindInputError
from steel_engine.loads.wind_cc import cc_pressures

router = APIRouter(prefix="/api/v1/coldformed", tags=["coldformed"])


class WindCCIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    surface: Literal["roof", "wall"]
    v: float = Field(gt=0, description="Basic wind speed, m/s (site value)")
    exposure: Exposure
    enclosure: Enclosure
    eave_height: float = Field(gt=0, description="mm")
    ridge_height: float = Field(gt=0, description="mm")
    roof_angle: float = Field(ge=0, le=45, description="degrees")
    span: float = Field(gt=0, description="mm")
    spacing: float = Field(gt=0, description="mm")
    kzt: float = 1.0
    ground_elevation: float | None = Field(default=None, description="m; None = Ke 1.0")


@router.post("/wind-cc")
def wind_cc(body: WindCCIn) -> dict[str, Any]:
    try:
        r = cc_pressures(
            body.surface,
            v_mps=body.v,
            exposure=body.exposure,
            enclosure=body.enclosure,
            eave_mm=body.eave_height,
            ridge_mm=body.ridge_height,
            theta_deg=body.roof_angle,
            span_mm=body.span,
            spacing_mm=body.spacing,
            kzt=body.kzt,
            ground_elevation_m=body.ground_elevation,
        )
    except WindInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    return asdict(r)


@router.post("/purlin", response_model=PurlinResult)
def purlin(body: PurlinInput) -> PurlinResult:
    try:
        return design_purlin(body)
    except PurlinError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
