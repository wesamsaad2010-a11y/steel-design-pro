"""Design code editions supported by the engine.

A project selects exactly one steel specification edition and one loads
standard edition. Editions are never mixed: a project referencing an edition
that is not registered here is rejected when it is loaded.

Edition status was verified on 2026-12-01 (see docs/architecture.md, sources):
  * ANSI/AISC 360-22 is the current published Specification (360-27 is only in
    public review and must not be implemented until published).
  * ASCE/SEI 7-22 is the current published loads standard (Supplements 1-3 exist).
"""

from __future__ import annotations

from enum import Enum


class DesignMethod(str, Enum):
    """AISC 360 design basis (AISC 360-22 Section B3.1 and B3.2)."""

    LRFD = "LRFD"
    ASD = "ASD"


class SteelCode(str, Enum):
    AISC_360_22 = "AISC 360-22"


class LoadCode(str, Enum):
    ASCE_7_22 = "ASCE 7-22"


SUPPORTED_STEEL_CODES: tuple[SteelCode, ...] = (SteelCode.AISC_360_22,)
SUPPORTED_LOAD_CODES: tuple[LoadCode, ...] = (LoadCode.ASCE_7_22,)

# Edition sets that are allowed together. Only one set exists today.
SUPPORTED_EDITION_SETS: tuple[tuple[SteelCode, LoadCode], ...] = (
    (SteelCode.AISC_360_22, LoadCode.ASCE_7_22),
)


def is_supported_edition_set(steel: SteelCode, loads: LoadCode) -> bool:
    """Return True when the steel and load code editions form a supported set."""
    return (steel, loads) in SUPPORTED_EDITION_SETS
