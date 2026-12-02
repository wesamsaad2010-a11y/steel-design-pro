"""Components and cladding wind pressures, ASCE 7-22 Chapter 30 Part 1
(low-rise buildings and buildings with h <= 60 ft), for purlins and girts.

p = qh Kd [(GCp) - (GCpi)]   (Eq. 30.3-1), not less than 16 psf (0.77 kPa)
net in either direction (Section 30.2.2).

(GCp) values read from the figures of ASCE 7-22 (curves are straight lines
on the log scale of effective wind area A, ft^2; constant outside the end
points):

* Figure 30.3-1, walls: zone 4 -1.1 (A <= 10) to -0.8 (A >= 500); zone 5
  -1.4 to -0.8; zones 4 and 5 positive +1.0 to +0.7. Note 5: reduced by 10 %
  when the roof angle is 10 degrees or less.
* Figure 30.3-2A, gable roofs theta <= 7 deg: zone 3 -3.2 (10) to -1.4 (500);
  zone 2 -2.3 (10) to -1.4 (500); zone 1 -1.7 (10) to -1.0 (500); zone 1'
  -0.9 (100) to -0.4 (1000); positive, all zones, +0.3 (10) to +0.2 (100).
* Figure 30.3-2B, 7 < theta <= 20 deg: zone 3 -3.6 (10) to -1.8 (100);
  zone 2 -2.7 (10) to -1.0 (200); zone 1 -2.0 (10) to -0.5 (300); positive
  +0.6 (10) to +0.3 (200).
* Figure 30.3-2C, 20 < theta <= 27 deg: zone 3 -3.0 (10) to -1.4 (100);
  zone 2 -2.5 (10) to -1.2 (100); zone 1 -1.5 (10) to -0.8 (200); positive
  +0.6 (10) to +0.3 (200).

Effective wind area (Section 26.2): span length times an effective width that
need not be less than one-third of the span. h is the mean roof height, but
the eave height for theta <= 10 deg (figure notations).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

from steel_engine.core.units import MM_PER_FOOT, psf_to_kpa
from steel_engine.loads.wind import (
    GCPI,
    KD_BUILDINGS,
    Enclosure,
    Exposure,
    WindInputError,
    velocity_pressure,
)

CC_VERIFIED = True
MIN_NET_PSF = 16.0  # Section 30.2.2

Curve = tuple[tuple[float, float], tuple[float, float]]  # (A ft2, GCp) end points

WALL: dict[str, Curve] = {
    "4": ((10.0, -1.1), (500.0, -0.8)),
    "5": ((10.0, -1.4), (500.0, -0.8)),
}
WALL_POS: Curve = ((10.0, 1.0), (500.0, 0.7))

ROOF_A: dict[str, Curve] = {  # Figure 30.3-2A, theta <= 7
    "1'": ((100.0, -0.9), (1000.0, -0.4)),
    "1": ((10.0, -1.7), (500.0, -1.0)),
    "2": ((10.0, -2.3), (500.0, -1.4)),
    "3": ((10.0, -3.2), (500.0, -1.4)),
}
ROOF_A_POS: Curve = ((10.0, 0.3), (100.0, 0.2))
ROOF_B: dict[str, Curve] = {  # Figure 30.3-2B, 7 < theta <= 20
    "1": ((10.0, -2.0), (300.0, -0.5)),
    "2": ((10.0, -2.7), (200.0, -1.0)),
    "3": ((10.0, -3.6), (100.0, -1.8)),
}
ROOF_B_POS: Curve = ((10.0, 0.6), (200.0, 0.3))
ROOF_C: dict[str, Curve] = {  # Figure 30.3-2C, 20 < theta <= 27
    "1": ((10.0, -1.5), (200.0, -0.8)),
    "2": ((10.0, -2.5), (100.0, -1.2)),
    "3": ((10.0, -3.0), (100.0, -1.4)),
}
ROOF_C_POS: Curve = ((10.0, 0.6), (200.0, 0.3))


def gcp(curve: Curve, area_ft2: float) -> float:
    (a0, g0), (a1, g1) = curve
    if area_ft2 <= a0:
        return g0
    if area_ft2 >= a1:
        return g1
    f = math.log10(area_ft2 / a0) / math.log10(a1 / a0)
    return g0 + (g1 - g0) * f


def roof_curves(theta_deg: float) -> tuple[str, dict[str, Curve], Curve]:
    if theta_deg < 0:
        raise WindInputError("Roof angle must not be negative")
    if theta_deg <= 7:
        return "Figure 30.3-2A", ROOF_A, ROOF_A_POS
    if theta_deg <= 20:
        return "Figure 30.3-2B", ROOF_B, ROOF_B_POS
    if theta_deg <= 27:
        return "Figure 30.3-2C", ROOF_C, ROOF_C_POS
    raise WindInputError(
        "Gable roofs steeper than 27 degrees (Figures 30.3-2D to G) are not implemented"
    )


def effective_area(span_mm: float, spacing_mm: float) -> float:
    """Effective wind area, mm^2 (Section 26.2)."""
    return span_mm * max(spacing_mm, span_mm / 3)


@dataclass(frozen=True)
class ZonePressure:
    zone: str
    gcp_pos: float
    gcp_neg: float
    p_in: float  # kPa, toward the surface (positive)
    p_out: float  # kPa, away from the surface (negative)


@dataclass(frozen=True)
class CCPressures:
    surface: Literal["roof", "wall"]
    figure: str
    h_mm: float
    qh_kpa: float
    kz: float
    area_m2: float
    area_ft2: float
    gcpi: float
    zones: tuple[ZonePressure, ...]
    notes: tuple[str, ...]


def cc_pressures(
    surface: Literal["roof", "wall"],
    *,
    v_mps: float,
    exposure: Exposure,
    enclosure: Enclosure,
    eave_mm: float,
    ridge_mm: float,
    theta_deg: float,
    span_mm: float,
    spacing_mm: float,
    kzt: float = 1.0,
    ground_elevation_m: float | None = None,
) -> CCPressures:
    if enclosure == "open":
        raise WindInputError("Open buildings use Chapter 30 Part 3 (not implemented)")
    mean = (eave_mm + ridge_mm) / 2
    h = eave_mm if theta_deg <= 10 else mean
    if h / MM_PER_FOOT > 60.0:
        raise WindInputError("Chapter 30 Part 1 applies to h <= 60 ft (18.3 m)")
    vp = velocity_pressure(h, v_mps, exposure, kzt, ground_elevation_m)
    area = effective_area(span_mm, spacing_mm)
    area_ft2 = area / MM_PER_FOOT**2
    gcpi = GCPI[enclosure]
    notes = [
        f"Eq. 30.3-1, Kd = {KD_BUILDINGS} (Table 26.6-1), (GCpi) = +/-{gcpi} (Table 26.13-1)",
        "h = eave height (theta <= 10 deg)" if theta_deg <= 10 else "h = mean roof height",
        f"Effective wind area = span x max(spacing, span/3) = {area / 1e6:.2f} m2",
        "Net pressure not less than 0.77 kPa (16 psf) in either direction (30.2.2)",
    ]
    if area_ft2 > 700:
        notes.append("Tributary area > 700 ft2 (65 m2): MWFRS provisions are permitted (30.2.3)")
    minimum = psf_to_kpa(MIN_NET_PSF)
    q = vp.q_kpa * KD_BUILDINGS
    zones = []
    if surface == "roof":
        figure, curves, pos = roof_curves(theta_deg)
        scale = 1.0
    else:
        figure, curves, pos = "Figure 30.3-1", WALL, WALL_POS
        scale = 0.9 if theta_deg <= 10 else 1.0
        if scale < 1:
            notes.append("(GCp) reduced by 10 % for theta <= 10 deg (Figure 30.3-1 note 5)")
    for zone, curve in curves.items():
        gp = scale * gcp(pos, area_ft2)
        gn = scale * gcp(curve, area_ft2)
        p_in = max(q * (gp + gcpi), minimum)
        p_out = min(q * (gn - gcpi), -minimum)
        zones.append(ZonePressure(zone, gp, gn, p_in, p_out))
    return CCPressures(
        surface,
        figure,
        h,
        vp.q_kpa,
        vp.kz,
        area / 1e6,
        area_ft2,
        gcpi,
        tuple(zones),
        tuple(notes),
    )
