"""Display units of the report. Engine values are N, mm, MPa; the report
shows them in the project's unit system (SI: kN, m, mm, MPa; US: kip, ft, in,
ksi) with the exact factors of steel_engine.core.units."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

from steel_engine.core.units import KPA_PER_PSF, MM_PER_FOOT, MM_PER_INCH, MPA_PER_KSI, N_PER_KIP

Kind = Literal[
    "force", "moment", "length", "long", "stress", "pressure", "area", "inertia",
    "modulus", "ratio", "force_per_length", "moment_per_length", "mass_per_length",
    "density",
]  # fmt: skip


@dataclass(frozen=True)
class Units:
    system: str  # "SI" | "US"

    @property
    def us(self) -> bool:
        return self.system == "US"

    def unit(self, kind: Kind) -> str:
        si = {
            "force": "kN", "moment": "kN·m", "length": "mm", "long": "m", "stress": "MPa",
            "pressure": "kPa", "area": "mm²", "inertia": "10^6 mm^4", "modulus": "10^3 mm³",
            "ratio": "", "force_per_length": "kN/m", "moment_per_length": "kN·m/m",
            "mass_per_length": "kg/m", "density": "kg/m³",
        }  # fmt: skip
        us = {
            "force": "kip", "moment": "kip·ft", "length": "in", "long": "ft", "stress": "ksi",
            "pressure": "psf", "area": "in²", "inertia": "in^4", "modulus": "in³",
            "ratio": "", "force_per_length": "kip/ft", "moment_per_length": "kip·ft/ft",
            "mass_per_length": "lb/ft", "density": "lb/ft³",
        }  # fmt: skip
        return (us if self.us else si)[kind]

    def value(self, kind: Kind, v: float) -> float:
        """Engine value (N, mm, MPa, kPa, kg) in display units."""
        if self.us:
            return {
                "force": v / N_PER_KIP,
                "moment": v / N_PER_KIP / MM_PER_FOOT,
                "length": v / MM_PER_INCH,
                "long": v / MM_PER_FOOT,
                "stress": v / MPA_PER_KSI,
                "pressure": v / KPA_PER_PSF,
                "area": v / MM_PER_INCH**2,
                "inertia": v / MM_PER_INCH**4,
                "modulus": v / MM_PER_INCH**3,
                "ratio": v,
                "force_per_length": v / N_PER_KIP * MM_PER_FOOT,
                "moment_per_length": v / N_PER_KIP,  # N mm/mm = N; kip ft/ft = kip
                "mass_per_length": v / 0.45359237 * MM_PER_FOOT / 1000,
                "density": v / 0.45359237 * (MM_PER_FOOT / 1000) ** 3,
            }[kind]
        return {
            "force": v / 1e3,
            "moment": v / 1e6,
            "length": v,
            "long": v / 1e3,
            "stress": v,
            "pressure": v,
            "area": v,
            "inertia": v / 1e6,
            "modulus": v / 1e3,
            "ratio": v,
            "force_per_length": v,  # N/mm = kN/m
            "moment_per_length": v / 1e3,  # N mm/mm = kN m/m
            "mass_per_length": v,
            "density": v,
        }[kind]

    def fmt(self, kind: Kind, v: float | None, digits: int = 3, unit: bool = False) -> str:
        if v is None:
            return "-"
        x = self.value(kind, v)
        tiny = (
            5e-5 if kind in ("force", "moment", "force_per_length", "moment_per_length") else 5e-7
        )
        if kind != "ratio" and abs(x) < tiny:  # solver round-off (0.05 N, 0.05 N m)
            x = 0.0
        s = num(x, digits)
        u = self.unit(kind)
        return f"{s} {u}" if unit and u else s


def num(v: float, digits: int = 3) -> str:
    """``digits`` significant figures, at least whole units, no exponent for
    ordinary magnitudes."""
    if v is None or (isinstance(v, float) and not math.isfinite(v)):
        return "-" if v is None else ("∞" if v > 0 else "-∞")
    if v == 0:
        return "0"
    mag = math.floor(math.log10(abs(v)))
    if mag >= 7 or mag < -4:
        return f"{v:.{digits - 1}e}"
    dec = max(0, digits - 1 - mag)
    return f"{v:.{dec}f}"


def ratio(v: float | None) -> str:
    if v is None:
        return "-"
    if not math.isfinite(v):
        return "∞"
    return f"{v:.3f}"
