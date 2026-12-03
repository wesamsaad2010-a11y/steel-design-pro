"""Project file schema (``.sdp.json``), version 1.5.0.

The project file is the source of truth for a project. It is a single JSON
document validated by these Pydantic models; ``schema/project.schema.json`` is
generated from them by ``tools/export_schema.py``.

1.0.0 (Phase 1) defined the project envelope. 1.1.0 (Phase 2) adds the
structural model: materials, sections, nodes, members and supports. Load cases
and combinations are defined in Phase 3 (1.2.0). 1.3.0 (Phase 5) adds the
member design inputs (buckling and unbraced lengths), 1.4.0 purlin inputs
and 1.5.0 (Phase 6) connection inputs.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from steel_engine.core.codes import (
    DesignMethod,
    LoadCode,
    SteelCode,
    is_supported_edition_set,
)
from steel_engine.core.units import UnitSystem
from steel_engine.model.design import MemberDesignParams
from steel_engine.model.elements import Material, Member, Node, SectionDef, Support
from steel_engine.model.loads import Combination, LoadCase

CURRENT_SCHEMA_VERSION = "1.5.0"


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
    # Purlin and girt design inputs (schema 1.4.0): {"roof": {...}, "wall": {...}}
    # in the fields of steel_engine.coldformed.purlin.PurlinInput plus "wind" inputs.
    purlins: dict[str, Any] = Field(default_factory=dict)
    # Connection design inputs (schema 1.5.0): {"shear_tab": {...}, "gusset": {...},
    # "base_plate": {...}} in the fields of the steel_engine.connections inputs.
    connections: dict[str, Any] = Field(default_factory=dict)


class TemplateRecord(StrictModel):
    """The template and parameters a model was generated from (for regeneration)."""

    name: Literal["frame_building", "canopy", "truss"]
    params: dict[str, Any]


class ModelData(StrictModel):
    """Structural model (schema 1.3.0). Units: mm, N, MPa, kg/m^3, degrees."""

    plane: Literal["3D", "XZ"] = "3D"
    template: TemplateRecord | None = None
    materials: list[Material] = Field(default_factory=list)
    sections: list[SectionDef] = Field(default_factory=list)
    nodes: list[Node] = Field(default_factory=list)
    members: list[Member] = Field(default_factory=list)
    supports: list[Support] = Field(default_factory=list)
    load_cases: list[LoadCase] = Field(default_factory=list)
    combinations: list[Combination] = Field(default_factory=list)
    member_design: list[MemberDesignParams] = Field(
        default_factory=list, description="Buckling and unbraced lengths for member design"
    )

    @model_validator(mode="after")
    def _consistency(self) -> ModelData:
        groups: list[tuple[str, list[str]]] = [
            ("material", [m.id for m in self.materials]),
            ("section", [s.id for s in self.sections]),
            ("node", [str(n.id) for n in self.nodes]),
            ("member", [str(m.id) for m in self.members]),
            ("support node", [str(s.node) for s in self.supports]),
            ("load case", [c.id for c in self.load_cases]),
            ("combination", [c.id for c in self.combinations]),
            ("member design entry", [str(p.member) for p in self.member_design]),
        ]
        for label, ids in groups:
            dupes = sorted({i for i in ids if ids.count(i) > 1})
            if dupes:
                raise ValueError(f"Duplicate {label} ids: {', '.join(dupes)}")
        node_ids = {n.id for n in self.nodes}
        member_ids = {m.id for m in self.members}
        case_ids = {c.id for c in self.load_cases}
        for case in self.load_cases:
            bad_n = sorted({ld.node for ld in case.nodal_loads} - node_ids)
            bad_m = sorted({ld.member for ld in case.member_loads} - member_ids)
            if bad_n or bad_m:
                raise ValueError(
                    f"Load case {case.id} references missing nodes {bad_n} or members {bad_m}"
                )
        bad = sorted({p.member for p in self.member_design} - member_ids)
        if bad:
            raise ValueError(f"Member design entries for missing members {bad}")
        for combo in self.combinations:
            unknown = sorted(set(combo.factors) - case_ids)
            if unknown:
                raise ValueError(f"Combination {combo.id} uses unknown load cases {unknown}")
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
