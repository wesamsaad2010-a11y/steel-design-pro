"""Section property container shared by rolled and built-up sections."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class SectionProperties(BaseModel):
    """Geometric properties in mm units (mm, mm^2, mm^3, mm^4, mm^6).

    Axis convention: x-x = major (strong) axis, y-y = minor axis.
    """

    model_config = ConfigDict(frozen=True)

    designation: str
    shape_type: str
    source: str
    validated: bool
    A: float
    d: float | None = None
    bf: float | None = None
    tw: float | None = None
    tf: float | None = None
    # Web clear height used for the h/tw slenderness (AISC Table B4.1): rolled
    # shapes exclude the fillets; welded shapes use the clear distance.
    h: float | None = None
    Ix: float
    Iy: float
    Sx: float
    Sy: float
    Zx: float
    Zy: float
    rx: float
    ry: float
    J: float
    Cw: float | None = None
    weight_per_m: float | None = None  # kg/m (for rolled sections, nominal)
    Sx_top: float | None = None
    Sx_bot: float | None = None
    # Unsymmetric / point-symmetric sections (cold-formed Z, angles)
    Ixy: float | None = None
    I1: float | None = None
    I2: float | None = None
    principal_angle_deg: float | None = None
    # Shear centre relative to the centroid (mm)
    x0: float | None = None
    y0: float | None = None
