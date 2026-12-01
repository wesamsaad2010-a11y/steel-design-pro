"""Request/response models specific to the HTTP API (the project document itself
is the engine's ProjectFile model)."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from steel_engine.core.codes import DesignMethod
from steel_engine.core.units import UnitSystem
from steel_engine.io.schema import BuildingType, ProjectFile, RiskCategory


class ModuleInfo(BaseModel):
    key: str
    name: str
    phase: int
    status: str


class HealthResponse(BaseModel):
    status: str
    api_version: str
    engine_version: str
    schema_version: str
    supported_codes: list[dict[str, str]]
    modules: list[ModuleInfo]


class ProjectCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=200)
    location: str = Field(default="", max_length=300)
    client: str = Field(default="", max_length=200)
    engineer: str = Field(default="", max_length=200)
    description: str = Field(default="", max_length=2000)
    building_type: BuildingType = BuildingType.PEMB
    risk_category: RiskCategory = RiskCategory.II
    method: DesignMethod = DesignMethod.LRFD
    units: UnitSystem = UnitSystem.SI


class ProjectSummary(BaseModel):
    id: str
    name: str
    building_type: str
    archived: bool
    version: int
    updated_at: datetime
    created_at: datetime


class ProjectEnvelope(BaseModel):
    """A stored project plus server bookkeeping."""

    version: int
    content_hash: str
    migrations_applied: list[str] = Field(default_factory=list)
    document: ProjectFile


class ProjectSave(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_version: int | None = Field(
        default=None, description="Version the client last loaded; mismatches return 409."
    )
    document: ProjectFile


class DuplicateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
