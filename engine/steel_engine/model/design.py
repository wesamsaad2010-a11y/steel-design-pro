"""Member design inputs stored in the project file (schema 1.3.0).

Lengths in mm; ``None`` means the member length. Under the Direct Analysis
Method of AISC 360-22 (Section C1) the effective length factor K = 1, so the
buckling lengths are the distances between points braced against that mode.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class MemberDesignParams(BaseModel):
    model_config = ConfigDict(extra="forbid")

    member: int = Field(ge=1)
    lc_major: float | None = Field(
        default=None, gt=0, description="Buckling length about the major axis x-x, mm"
    )
    lc_minor: float | None = Field(
        default=None, gt=0, description="Buckling length about the minor axis y-y, mm"
    )
    lc_torsion: float | None = Field(
        default=None, gt=0, description="Torsional buckling length; None = lc_minor"
    )
    lb_pos: float | None = Field(
        default=None,
        gt=0,
        description="Unbraced length of the flange on the local +z side when it is in "
        "compression (top flange of beams and rafters), mm",
    )
    lb_neg: float | None = Field(
        default=None,
        gt=0,
        description="Unbraced length of the flange on the local -z side when it is in "
        "compression (bottom flange of beams and rafters), mm",
    )
