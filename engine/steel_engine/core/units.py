"""Unit systems and exact conversion factors.

Internal engine units (used from Phase 2 onwards): N, mm, MPa (N/mm^2), kN*m for
reporting moments. Conversions are applied only at the input/output boundary.

All factors below are exact by definition:
  * 1 in = 25.4 mm (international yard and pound agreement, 1959).
  * 1 lbf = 0.45359237 kg * 9.80665 m/s^2 = 4.4482216152605 N.
  * 1 ft = 12 in.
"""

from __future__ import annotations

from enum import Enum


class UnitSystem(str, Enum):
    SI = "SI"  # kN, m, mm, MPa
    US = "US"  # kip, ft, in, ksi


MM_PER_INCH = 25.4
MM_PER_FOOT = 12 * MM_PER_INCH
N_PER_LBF = 0.45359237 * 9.80665
N_PER_KIP = 1000 * N_PER_LBF
MPA_PER_KSI = N_PER_KIP / (MM_PER_INCH**2)


def inch_to_mm(value: float) -> float:
    return value * MM_PER_INCH


def mm_to_inch(value: float) -> float:
    return value / MM_PER_INCH


def kip_to_n(value: float) -> float:
    return value * N_PER_KIP


def n_to_kip(value: float) -> float:
    return value / N_PER_KIP


def ksi_to_mpa(value: float) -> float:
    return value * MPA_PER_KSI


def mpa_to_ksi(value: float) -> float:
    return value / MPA_PER_KSI


# Pressure: 1 psf = 1 lbf/ft^2; 1 kPa = 1 kN/m^2 = 1e-3 N/mm^2.
KPA_PER_PSF = N_PER_LBF / (MM_PER_FOOT**2) * 1000.0  # N/mm^2 -> kPa


def psf_to_kpa(value: float) -> float:
    return value * KPA_PER_PSF


def kpa_to_psf(value: float) -> float:
    return value / KPA_PER_PSF


def mph_to_mps(value: float) -> float:
    return value * 0.44704  # exact: 1 mi = 1609.344 m
