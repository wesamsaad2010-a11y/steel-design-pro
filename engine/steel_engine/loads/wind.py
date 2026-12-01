"""Wind velocity pressure, ASCE 7-22 Chapter 26.

qz = 0.00256 Kz Kzt Ke V^2 (psf, V in mi/h), Eq. 26.10-1. In ASCE 7-22 the
directionality factor Kd is applied in the pressure equations of Chapters
27-30 rather than inside qz; ``design_pressure`` below does that.

Kz (Table 26.10-1, note 1): Kz = 2.41 (15/zg)^(2/alpha) for z < 15 ft,
2.41 (z/zg)^(2/alpha) for 15 ft <= z <= zg and 2.41 for zg < z <= 3,280 ft,
with the terrain constants of Table 26.11-1. Table footnote: use 0.70 in
Chapter 28, Exposure B, when z < 30 ft. Ke (Table 26.9-1 note): Ke = exp(-0.0000362 zg_e)
with ground elevation zg_e in ft (Ke = 1.0 may be used). Kd = 0.85 for
building MWFRS and C&C (Table 26.6-1). GCpi per Table 26.13-1.

These constants were checked against ASCE 7-22 (``WIND_VERIFIED``). The basic wind speed V is always an input: it must come
from the ASCE 7-22 maps / ASCE Hazard Tool for the site, or from the local
code where the project is located; the engine never assumes it.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

from steel_engine.core.units import MM_PER_FOOT, psf_to_kpa

WIND_VERIFIED = True

Exposure = Literal["B", "C", "D"]
Enclosure = Literal["enclosed", "partially_enclosed", "partially_open", "open"]

# Table 26.11-1 (ASCE 7-22): alpha, zg (ft)
TERRAIN: dict[str, tuple[float, float]] = {
    "B": (7.5, 3280.0),
    "C": (9.8, 2460.0),
    "D": (11.5, 1935.0),
}
KD_BUILDINGS = 0.85  # Table 26.6-1, MWFRS and C&C of buildings
GCPI: dict[str, float] = {  # Table 26.13-1, magnitude (applied as + and -)
    "enclosed": 0.18,
    "partially_enclosed": 0.55,
    "partially_open": 0.18,
    "open": 0.0,
}


class WindInputError(ValueError):
    pass


KZ_MAX_HEIGHT_FT = 3280.0  # Table 26.10-1 note 1 upper limit
KZ_MIN_CH28_B = 0.70  # Table 26.10-1 footnote, Chapter 28 Exposure B, z < 30 ft


def kz(z_mm: float, exposure: Exposure, *, chapter28: bool = False) -> float:
    alpha, zg = TERRAIN[exposure]
    z_ft = z_mm / MM_PER_FOOT
    if z_ft > KZ_MAX_HEIGHT_FT:
        raise WindInputError(f"Height {z_ft:.0f} ft is above {KZ_MAX_HEIGHT_FT:g} ft")
    if chapter28 and exposure == "B" and z_ft < 30.0:
        return KZ_MIN_CH28_B
    if z_ft > zg:
        return 2.41
    return 2.41 * (max(z_ft, 15.0) / zg) ** (2.0 / alpha)


def ke(ground_elevation_m: float) -> float:
    zg_ft = ground_elevation_m * 1000.0 / MM_PER_FOOT
    return math.exp(-0.0000362 * zg_ft)


@dataclass(frozen=True)
class VelocityPressure:
    z_mm: float
    kz: float
    kzt: float
    ke: float
    v_mph: float
    q_psf: float
    q_kpa: float


def velocity_pressure(
    z_mm: float,
    v_mps: float,
    exposure: Exposure,
    kzt: float = 1.0,
    ground_elevation_m: float | None = None,
    *,
    chapter28: bool = False,
) -> VelocityPressure:
    """qz at height z. ``ground_elevation_m`` None means Ke = 1.0."""
    if v_mps <= 0:
        raise WindInputError("Basic wind speed V must be positive")
    if kzt < 1.0:
        raise WindInputError("Kzt is not less than 1.0")
    v_mph = v_mps / 0.44704
    k = kz(z_mm, exposure, chapter28=chapter28)
    e = 1.0 if ground_elevation_m is None else ke(ground_elevation_m)
    q = 0.00256 * k * kzt * e * v_mph**2
    return VelocityPressure(z_mm, k, kzt, e, v_mph, q, psf_to_kpa(q))


def design_pressure(q_kpa: float, gcp: float, gcpi: float, kd: float = KD_BUILDINGS) -> float:
    """p = q Kd [(GCp) - (GCpi)] in kPa (positive toward the surface)."""
    return q_kpa * kd * (gcp - gcpi)
