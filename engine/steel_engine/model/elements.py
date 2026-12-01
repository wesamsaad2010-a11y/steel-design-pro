"""Structural model items stored in the project file (schema 1.1.0+).

Internal units: millimetres (mm), newtons (N), megapascals (MPa), kg/m^3,
degrees for angles. See docs/sign-conventions.md for axes.
"""

from __future__ import annotations

from enum import Enum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Material(_Strict):
    id: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=100)
    standard: str = Field(default="", max_length=100)
    Fy: float = Field(gt=0, le=1000, description="Specified minimum yield stress, MPa")
    Fu: float = Field(gt=0, le=1500, description="Specified minimum tensile strength, MPa")
    E: float = Field(gt=0, description="Modulus of elasticity, MPa")
    G: float = Field(gt=0, description="Shear modulus, MPa")
    nu: float = Field(gt=0, lt=0.5, description="Poisson's ratio")
    density: float = Field(gt=0, description="kg/m^3")
    source: str = Field(default="", max_length=300)
    custom: bool = False

    @model_validator(mode="after")
    def _fu_above_fy(self) -> Material:
        if self.Fu < self.Fy:
            raise ValueError(
                f"Material {self.id}: Fu ({self.Fu}) must not be less than Fy ({self.Fy})"
            )
        return self


class AiscSection(_Strict):
    kind: Literal["aisc"] = "aisc"
    id: str = Field(min_length=1, max_length=40)
    designation: str = Field(
        min_length=1, max_length=40, description="AISC_Manual_Label, e.g. W18X35"
    )
    database: str = Field(default="AISC Shapes Database v16.0")


class EuropeanSection(_Strict):
    """Hot-rolled European section from the imported ArcelorMittal catalogue."""

    kind: Literal["en"] = "en"
    id: str = Field(min_length=1, max_length=40)
    designation: str = Field(min_length=1, max_length=40, description="e.g. IPE 300, HE 300 B")
    database: str = Field(default="ArcelorMittal Sections and Merchant Bars (EN 10365)")


class BuiltUpISection(_Strict):
    """Welded I-section from three plates (no fillet welds modelled)."""

    kind: Literal["built_up_i"] = "built_up_i"
    id: str = Field(min_length=1, max_length=40)
    name: str = Field(default="", max_length=60)
    d: float = Field(gt=0, description="Overall depth, mm")
    bf_top: float = Field(gt=0)
    tf_top: float = Field(gt=0)
    bf_bot: float = Field(gt=0)
    tf_bot: float = Field(gt=0)
    tw: float = Field(gt=0)

    @model_validator(mode="after")
    def _geometry(self) -> BuiltUpISection:
        if self.tf_top + self.tf_bot >= self.d:
            raise ValueError(f"Section {self.id}: flange thicknesses exceed depth")
        if self.tw >= min(self.bf_top, self.bf_bot):
            raise ValueError(f"Section {self.id}: web thicker than a flange is wide")
        return self


class ColdFormedSection(_Strict):
    """Cold-formed lipped C or Z section (purlins, girts), defined by its geometry.

    Dimensions are out-to-out (D, B, lip) with the base-metal thickness t and
    the inside bend radius R. Gross properties only; effective properties per
    AISI S100 are computed in the design phase.
    """

    kind: Literal["cf_lipped_c", "cf_lipped_z"]
    id: str = Field(min_length=1, max_length=40)
    name: str = Field(default="", max_length=60)
    D: float = Field(gt=0, le=600, description="Overall depth, mm")
    B: float = Field(gt=0, le=200, description="Flange width, mm")
    lip: float = Field(ge=0, le=60, description="Lip length (0 = unlipped), mm")
    t: float = Field(gt=0, le=8, description="Base-metal thickness, mm")
    R: float = Field(ge=0, le=20, description="Inside bend radius, mm")

    @model_validator(mode="after")
    def _geometry(self) -> ColdFormedSection:
        corner = self.R + self.t
        if self.B <= 2 * corner or self.D <= 2 * corner:
            raise ValueError(f"Section {self.id}: flange or web too short for the bend radius")
        if self.lip and self.lip <= corner:
            raise ValueError(f"Section {self.id}: lip too short for the bend radius")
        if self.lip >= self.D / 2:
            raise ValueError(f"Section {self.id}: lip longer than half the depth")
        return self


SectionDef = Annotated[
    AiscSection | EuropeanSection | BuiltUpISection | ColdFormedSection,
    Field(discriminator="kind"),
]


class Node(_Strict):
    id: int = Field(ge=1)
    x: float
    y: float
    z: float


class MemberRole(str, Enum):
    COLUMN = "column"
    RAFTER = "rafter"
    BEAM = "beam"
    BRACE = "brace"
    TRUSS_CHORD = "truss_chord"
    TRUSS_WEB = "truss_web"
    EAVE_STRUT = "eave_strut"
    STRUT = "strut"
    OTHER = "other"


class EndRelease(_Strict):
    """True = released (moment/torsion not transferred) at that member end."""

    torsion: bool = False
    my: bool = False
    mz: bool = False


class Member(_Strict):
    id: int = Field(ge=1)
    node_i: int = Field(ge=1)
    node_j: int = Field(ge=1)
    role: MemberRole = MemberRole.OTHER
    section: str | None = Field(default=None, description="Section id; None = not assigned yet")
    material: str | None = None
    element: Literal["frame", "truss"] = "frame"
    beta: float = Field(
        default=0.0, ge=-360, le=360, description="Roll angle about member axis, deg"
    )
    release_i: EndRelease = Field(default_factory=EndRelease)
    release_j: EndRelease = Field(default_factory=EndRelease)
    group: str = Field(default="", max_length=40)
    label: str = Field(default="", max_length=40)

    @model_validator(mode="after")
    def _distinct_nodes(self) -> Member:
        if self.node_i == self.node_j:
            raise ValueError(f"Member {self.id} starts and ends at node {self.node_i}")
        return self


class Support(_Strict):
    node: int = Field(ge=1)
    ux: bool = True
    uy: bool = True
    uz: bool = True
    rx: bool = False
    ry: bool = False
    rz: bool = False

    @property
    def kind(self) -> str:
        if all((self.ux, self.uy, self.uz, self.rx, self.ry, self.rz)):
            return "fixed"
        if all((self.ux, self.uy, self.uz)) and not any((self.rx, self.ry, self.rz)):
            return "pinned"
        return "custom"


def pinned(node: int) -> Support:
    return Support(node=node)


def fixed(node: int) -> Support:
    return Support(node=node, rx=True, ry=True, rz=True)
