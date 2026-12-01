"""Phase 2 endpoints: materials, sections, geometry templates, model checks.

All lengths are millimetres, stresses MPa (engine internal units). The app
converts for display.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Body, HTTPException, Query
from pydantic import BaseModel, TypeAdapter, ValidationError
from steel_engine.io.schema import ModelData
from steel_engine.materials import ALL_MATERIALS
from steel_engine.model.checks import check_model
from steel_engine.model.elements import Material, SectionDef
from steel_engine.model.templates import (
    CanopyParams,
    FrameBuildingParams,
    GeneratedModel,
    TrussParams,
    canopy,
    frame_building,
    truss,
)
from steel_engine.sections import aisc, european
from steel_engine.sections.properties import SectionProperties
from steel_engine.sections.resolve import SectionNotFound, resolve

router = APIRouter(prefix="/api/v1", tags=["modelling"])

FAMILIES = [
    {"key": "W", "name": "W shapes", "source": "aisc"},
    {"key": "S", "name": "S shapes", "source": "aisc"},
    {"key": "M", "name": "M shapes", "source": "aisc"},
    {"key": "HP", "name": "HP shapes", "source": "aisc"},
    {"key": "C", "name": "Channels (C)", "source": "aisc"},
    {"key": "MC", "name": "Channels (MC)", "source": "aisc"},
    {"key": "L", "name": "Angles", "source": "aisc"},
    {"key": "HSS_RECT", "name": "HSS rectangular and square", "source": "aisc"},
    {"key": "HSS_ROUND", "name": "HSS round", "source": "aisc"},
    {"key": "PIPE", "name": "Pipe", "source": "aisc"},
    {"key": "IPE", "name": "IPE (EN)", "source": "en"},
    {"key": "HE", "name": "HE A/B/M/AA (EN)", "source": "en"},
    {"key": "HL", "name": "HL (EN)", "source": "en"},
    {"key": "HD", "name": "HD (EN)", "source": "en"},
    {"key": "HP_EN", "name": "HP bearing piles (EN)", "source": "en"},
    {"key": "UB", "name": "UB (EN)", "source": "en"},
    {"key": "UC", "name": "UC (EN)", "source": "en"},
    {"key": "UPE", "name": "UPE channels (EN)", "source": "en"},
    {"key": "UPN", "name": "UPN channels (EN)", "source": "en"},
    {"key": "PFC", "name": "PFC channels (EN)", "source": "en"},
    {"key": "BUILT_UP_I", "name": "Built-up welded I-sections", "source": "calculated"},
    {"key": "CF_LIPPED_C", "name": "Cold-formed lipped C", "source": "calculated"},
    {"key": "CF_LIPPED_Z", "name": "Cold-formed lipped Z", "source": "calculated"},
]


class SectionFamily(BaseModel):
    key: str
    name: str
    source: str
    available: bool
    note: str = ""


class ModelIssueOut(BaseModel):
    severity: Literal["error", "warning"]
    code: str
    message: str


class TemplateResult(BaseModel):
    model: GeneratedModel
    issues: list[ModelIssueOut]


@router.get("/materials", response_model=list[Material])
def materials() -> list[Material]:
    return list(ALL_MATERIALS)


@router.get("/sections/families", response_model=list[SectionFamily])
def section_families() -> list[SectionFamily]:
    have = {"aisc": aisc.available(), "en": european.available(), "calculated": True}
    out = []
    for f in FAMILIES:
        src = f["source"]
        if src == "calculated":
            note = "Defined by dimensions; properties calculated and verified"
        elif not have[src]:
            note = (
                "AISC Shapes Database not imported on this server"
                if src == "aisc"
                else "European section catalogue not imported on this server"
            )
        else:
            note = aisc.DATABASE_NAME if src == "aisc" else european.database_name()
        out.append(SectionFamily(**f, available=have[src], note=note))
    return out


@router.get("/sections/aisc", response_model=list[SectionProperties])
def search_aisc(
    family: str | None = None, q: str = "", limit: int = Query(default=100, ge=1, le=1000)
) -> list[SectionProperties]:
    if not aisc.available():
        raise HTTPException(status_code=503, detail="AISC Shapes Database is not imported")
    return aisc.search(family, q, limit)


@router.get("/sections/aisc/{designation}", response_model=SectionProperties)
def get_aisc(designation: str) -> SectionProperties:
    if not aisc.available():
        raise HTTPException(status_code=503, detail="AISC Shapes Database is not imported")
    props = aisc.get(designation)
    if props is None:
        raise HTTPException(status_code=404, detail=f"{designation} is not in {aisc.DATABASE_NAME}")
    return props


@router.get("/sections/en", response_model=list[SectionProperties])
def search_en(
    family: str | None = None, q: str = "", limit: int = Query(default=100, ge=1, le=1000)
) -> list[SectionProperties]:
    if not european.available():
        raise HTTPException(status_code=503, detail="European section catalogue is not imported")
    return european.search(family, q, limit)


@router.get("/sections/en/{designation}", response_model=SectionProperties)
def get_en(designation: str) -> SectionProperties:
    if not european.available():
        raise HTTPException(status_code=503, detail="European section catalogue is not imported")
    props = european.get(designation)
    if props is None:
        raise HTTPException(
            status_code=404, detail=f"{designation} is not in {european.database_name()}"
        )
    return props


_section_adapter: TypeAdapter[Any] = TypeAdapter(SectionDef)


@router.post("/sections/properties", response_model=SectionProperties)
def section_properties(body: Annotated[dict[str, Any], Body()]) -> SectionProperties:
    """Properties of any project section definition (AISC, EN, built-up or cold-formed)."""
    try:
        section = _section_adapter.validate_python(body)
        return resolve(section)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors(include_url=False)) from None
    except SectionNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from None


def _issues(model: GeneratedModel | ModelData, section_ids: set[str]) -> list[ModelIssueOut]:
    material_ids = {m.id for m in ALL_MATERIALS}
    if isinstance(model, ModelData):
        material_ids |= {m.id for m in model.materials}
    return [
        ModelIssueOut(severity=i.severity, code=i.code, message=i.message)
        for i in check_model(model.nodes, model.members, model.supports, section_ids, material_ids)
    ]


@router.post("/templates/frame-building", response_model=TemplateResult)
def template_frame_building(params: FrameBuildingParams) -> TemplateResult:
    model = frame_building(params)
    return TemplateResult(model=model, issues=_issues(model, _assigned(model)))


@router.post("/templates/canopy", response_model=TemplateResult)
def template_canopy(params: CanopyParams) -> TemplateResult:
    model = canopy(params)
    return TemplateResult(model=model, issues=_issues(model, _assigned(model)))


@router.post("/templates/truss", response_model=TemplateResult)
def template_truss(params: TrussParams) -> TemplateResult:
    model = truss(params)
    return TemplateResult(model=model, issues=_issues(model, _assigned(model)))


def _assigned(model: GeneratedModel) -> set[str]:
    # Section ids in a freshly generated model are checked when it is saved into a
    # project with its section list; here only assignment is reported.
    return {m.section for m in model.members if m.section}


@router.post("/model/check", response_model=list[ModelIssueOut])
def model_check(model: ModelData) -> list[ModelIssueOut]:
    issues = _issues(model, {s.id for s in model.sections})
    for sec in model.sections:
        try:
            resolve(sec)
        except SectionNotFound as exc:
            issues.append(ModelIssueOut(severity="error", code="unknown_section", message=str(exc)))
    return issues
