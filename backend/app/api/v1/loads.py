"""Phase 3 endpoints: load generators and ASCE 7-22 load combinations.

Each generator returns a LoadCase that the app stores in the project's model.
Units: mm, N, kPa for area loads, m/s for wind speed, g for SDS/SD1/S1.
Rain (Chapter 8) and snow (Chapter 7) loads are deferred.
"""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator
from steel_engine.io.schema import ModelData
from steel_engine.loads.combinations import CombinationError, CombinationOptions, generate
from steel_engine.loads.gravity import LoadGenerationError, area_load_case, roof_live_case
from steel_engine.loads.seismic import SeismicInputError, elf_case, elf_coefficient
from steel_engine.loads.service import LoadServiceError, node_heights, seismic_weight_nodes
from steel_engine.loads.wind import VelocityPressure, WindInputError, velocity_pressure
from steel_engine.loads.wind_low_rise import (
    WindLowRiseInput,
    low_rise_wind_cases,
    minimum_wind_cases,
)
from steel_engine.model.loads import Combination, LoadCase, LoadType

router = APIRouter(prefix="/api/v1/loads", tags=["loads"])

_ERRORS = (
    LoadGenerationError,
    CombinationError,
    SeismicInputError,
    LoadServiceError,
    WindInputError,
)


class _In(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AreaLoadIn(_In):
    model: ModelData
    case_id: str
    name: str = ""
    type: Literal[LoadType.DEAD, LoadType.LIVE, LoadType.ROOF_LIVE]
    q_kPa: float = Field(gt=0, le=100)
    projected: bool = False
    single_width: float | None = Field(default=None, gt=0)
    self_weight: bool = Field(
        default=False, description="Also include member self-weight (dead load cases only)"
    )

    @model_validator(mode="after")
    def _self_weight_on_dead(self) -> AreaLoadIn:
        if self.self_weight and self.type != LoadType.DEAD:
            raise ValueError("Self-weight can only be added to a dead load case")
        return self


class RoofLiveIn(_In):
    model: ModelData
    case_id: str = "Lr"
    reduce: bool = True
    single_width: float | None = Field(default=None, gt=0)


class SeismicIn(_In):
    model: ModelData
    case_id: str
    direction: Literal["X", "Y"]
    sds: float = Field(gt=0, le=5)
    sd1: float = Field(gt=0, le=5)
    s1: float = Field(ge=0, le=5)
    tl: float = Field(gt=0, le=20)
    r: float = Field(gt=0, le=10, description="Response modification coefficient, Table 12.2-1")
    risk_category: Literal["I", "II", "III", "IV"]
    period_type: Literal["steel_moment_frame", "steel_ebf_brbf", "other"]
    dead_cases: list[str] = Field(default_factory=list)
    include_self_weight: bool = True
    hn: float | None = Field(default=None, gt=0, description="Structural height, mm")


class WindVelocityIn(_In):
    z: float = Field(ge=0, description="Height, mm")
    v: float = Field(gt=0, le=150, description="Basic wind speed V, m/s")
    exposure: Literal["B", "C", "D"]
    kzt: float = Field(default=1.0, ge=1.0)
    ground_elevation_m: float | None = None


class WindLowRiseIn(_In):
    model: ModelData
    v: float = Field(gt=0, le=150, description="Basic wind speed V, m/s")
    exposure: Literal["B", "C", "D"]
    enclosure: Literal["enclosed", "partially_enclosed", "partially_open", "open"]
    kzt: float = Field(default=1.0, ge=1.0)
    ground_elevation_m: float | None = None
    single_width: float | None = Field(default=None, gt=0)
    building_length: float | None = Field(default=None, gt=0)
    end_frame: bool = False
    case_prefix: str = Field(default="W", pattern=r"^[A-Za-z]{1,6}$")
    include_minimum: bool = True


class CombinationsIn(_In):
    load_cases: list[LoadCase]
    lrfd: bool = True
    asd: bool = True
    live_factor_reduced: bool = False
    sds: float | None = Field(default=None, gt=0)
    rho: float = Field(default=1.0, ge=1.0, le=1.3)


def _fail(exc: Exception) -> HTTPException:
    return HTTPException(status_code=422, detail=str(exc))


@router.post("/area", response_model=LoadCase)
def area_load(body: AreaLoadIn) -> LoadCase:
    try:
        case = area_load_case(
            body.case_id,
            body.type,
            body.q_kPa,
            body.model.nodes,
            body.model.members,
            projected=body.projected,
            name=body.name,
            single_width=body.single_width,
        )
        if body.self_weight:
            case = case.model_copy(update={"self_weight": True})
        return case
    except _ERRORS as exc:
        raise _fail(exc) from None


@router.post("/roof-live", response_model=LoadCase)
def roof_live(body: RoofLiveIn) -> LoadCase:
    try:
        return roof_live_case(
            body.case_id,
            body.model.nodes,
            body.model.members,
            reduce=body.reduce,
            single_width=body.single_width,
        )
    except _ERRORS as exc:
        raise _fail(exc) from None


@router.post("/seismic-elf", response_model=LoadCase)
def seismic(body: SeismicIn) -> LoadCase:
    try:
        heights = node_heights(body.model)
        hn = body.hn or max(heights.values())
        res = elf_coefficient(
            sds=body.sds,
            sd1=body.sd1,
            s1=body.s1,
            tl=body.tl,
            r=body.r,
            risk_category=body.risk_category,
            hn_mm=hn,
            period_type=body.period_type,
        )
        weights = seismic_weight_nodes(body.model, body.dead_cases, body.include_self_weight)
        inputs = body.model_dump(exclude={"model", "case_id"}) | {"hn_mm": hn}
        return elf_case(body.case_id, body.direction, weights, heights, res, inputs)
    except _ERRORS as exc:
        raise _fail(exc) from None


@router.post("/wind/velocity-pressure", response_model=VelocityPressure)
def wind_velocity(body: WindVelocityIn) -> VelocityPressure:
    try:
        return velocity_pressure(body.z, body.v, body.exposure, body.kzt, body.ground_elevation_m)
    except _ERRORS as exc:
        raise _fail(exc) from None


@router.post("/wind/low-rise", response_model=list[LoadCase])
def wind_low_rise(body: WindLowRiseIn) -> list[LoadCase]:
    try:
        inp = WindLowRiseInput(
            v_mps=body.v,
            exposure=body.exposure,
            enclosure=body.enclosure,
            kzt=body.kzt,
            ground_elevation_m=body.ground_elevation_m,
            single_width=body.single_width,
            building_length=body.building_length,
            end_frame=body.end_frame,
            case_prefix=body.case_prefix,
        )
        cases = low_rise_wind_cases(body.model.nodes, body.model.members, inp)
        if body.include_minimum:
            cases += minimum_wind_cases(body.model.nodes, body.model.members, inp)
        return cases
    except _ERRORS as exc:
        raise _fail(exc) from None


@router.post("/combinations", response_model=list[Combination])
def combinations(body: CombinationsIn) -> list[Combination]:
    try:
        return generate(
            body.load_cases,
            CombinationOptions(
                lrfd=body.lrfd,
                asd=body.asd,
                live_factor_reduced=body.live_factor_reduced,
                sds=body.sds,
                rho=body.rho,
            ),
        )
    except _ERRORS as exc:
        raise _fail(exc) from None
