"""Project file schema (``.sdp.json``), version 1.0.0.

The project file is the source of truth for a project. It is a single JSON
document validated by these Pydantic models; ``schema/project.schema.json`` is
generated from them by ``tools/export_schema.py``.

Phase 1 defines the project envelope (information, codes, settings). The
structural model collections (nodes, members, loads, ...) are present so that
the file layout is stable, but their item schemas are defined in later phases.
Until then they must be empty lists and are rejected otherwise.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from steel_engine.core.codes import (
    DesignMethod,
    LoadCode,
    SteelCode,
    is_supported_edition_set,
)
from steel_engine.core.units import UnitSystem

CURRENT_SCHEMA_VERSION = "1.0.0"


def _utcnow() -> datetime:
    return datetime.now(UTC).replace(microsecond=0)


class BuildingType(str, Enum):
    """Structure types in the product scope."""

    PEMB = "pemb"
    INDUSTRIAL_FACTORY = "industrial_factory"
    WAREHOUSE = "warehouse"
    WORKSHOP = "workshop"
    HANGAR = "hangar"
    SHED = "shed"
    PORTAL_SINGLE_SPAN = "portal_single_span"
    PORTAL_MULTI_SPAN = "portal_multi_span"
    PARKING_SHADE = "parking_shade"
    CARPORT = "carport"
    ENTRANCE_CANOPY = "entrance_canopy"
    PEDESTRIAN_SHADE = "pedestrian_shade"
    LARGE_SPAN_ROOF = "large_span_roof"
    CANTILEVER_CANOPY = "cantilever_canopy"
    OTHER = "other"


class RiskCategory(str, Enum):
    """ASCE/SEI 7-22 Table 1.5-1 risk categories."""

    I = "I"
    II = "II"
    III = "III"
    IV = "IV"


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ProjectInfo(StrictModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str = Field(min_length=1, max_length=200)
    location: str = Field(default="", max_length=300)
    client: str = Field(default="", max_length=200)
    engineer: str = Field(default="", max_length=200)
    building_type: BuildingType = BuildingType.PEMB
    risk_category: RiskCategory = RiskCategory.II
    revision: str = Field(default="A", min_length=1, max_length=10)
    description: str = Field(default="", max_length=2000)
    archived: bool = False
    created_at: datetime = Field(default_factory=_utcnow)
    updated_at: datetime = Field(default_factory=_utcnow)

    @field_validator("id")
    @classmethod
    def _id_is_uuid(cls, value: str) -> str:
        uuid.UUID(value)
        return value


class CodeSelection(StrictModel):
    steel: SteelCode = SteelCode.AISC_360_22
    loads: LoadCode = LoadCode.ASCE_7_22
    method: DesignMethod = DesignMethod.LRFD

    @model_validator(mode="after")
    def _single_edition_set(self) -> CodeSelection:
        if not is_supported_edition_set(self.steel, self.loads):
            raise ValueError(
                f"Unsupported code edition combination: {self.steel.value} with "
                f"{self.loads.value}. Editions must not be mixed."
            )
        return self


class ProjectSettings(StrictModel):
    units: UnitSystem = UnitSystem.SI
    # Serviceability and analysis settings are defined in Phases 4-5.
    serviceability: dict[str, Any] = Field(default_factory=dict)
    analysis: dict[str, Any] = Field(default_factory=dict)


class ModelData(StrictModel):
    """Structural model collections. Item schemas arrive in Phase 2-3."""

    materials: list[dict[str, Any]] = Field(default_factory=list)
    sections: list[dict[str, Any]] = Field(default_factory=list)
    nodes: list[dict[str, Any]] = Field(default_factory=list)
    members: list[dict[str, Any]] = Field(default_factory=list)
    supports: list[dict[str, Any]] = Field(default_factory=list)
    load_cases: list[dict[str, Any]] = Field(default_factory=list)
    combinations: list[dict[str, Any]] = Field(default_factory=list)

    @model_validator(mode="after")
    def _empty_until_defined(self) -> ModelData:
        filled = [name for name, value in self if value]
        if filled:
            raise ValueError(
                "Schema 1.0.0 does not yet define structural model items; "
                f"these collections must be empty: {', '.join(filled)}"
            )
        return self


class ResultsData(StrictModel):
    analysis: list[dict[str, Any]] = Field(default_factory=list)
    design: list[dict[str, Any]] = Field(default_factory=list)


class OutputsData(StrictModel):
    drawings: list[dict[str, Any]] = Field(default_factory=list)
    reports: list[dict[str, Any]] = Field(default_factory=list)


class ProjectFile(StrictModel):
    """Root of a ``.sdp.json`` project document."""

    schema_version: str = CURRENT_SCHEMA_VERSION
    engine_version: str = ""
    project: ProjectInfo
    codes: CodeSelection = Field(default_factory=CodeSelection)
    settings: ProjectSettings = Field(default_factory=ProjectSettings)
    model: ModelData = Field(default_factory=ModelData)
    results: ResultsData = Field(default_factory=ResultsData)
    outputs: OutputsData = Field(default_factory=OutputsData)

    @field_validator("schema_version")
    @classmethod
    def _current_version(cls, value: str) -> str:
        if value != CURRENT_SCHEMA_VERSION:
            raise ValueError(
                f"schema_version {value!r} must be migrated to {CURRENT_SCHEMA_VERSION} "
                "before validation (use steel_engine.io.load_project)."
            )
        return value
