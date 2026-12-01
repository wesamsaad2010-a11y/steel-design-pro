"""Calculation status flags shared by every engine module.

Every result produced by the engine carries one of these flags. The UI and the
PDF report must display all of them; NOT_IMPLEMENTED and NOT_VALIDATED are
never hidden.
"""

from __future__ import annotations

from enum import Enum


class CalcStatus(str, Enum):
    """Outcome of a calculation or design check."""

    PASS = "PASS"
    """Check performed with a validated method and demand <= capacity."""

    FAIL = "FAIL"
    """Check performed with a validated method and demand > capacity."""

    WARNING = "WARNING"
    """Check performed but an assumption or limit needs engineer attention."""

    NOT_IMPLEMENTED = "NOT_IMPLEMENTED"
    """The limit state or calculation exists in the code but not yet in the engine."""

    NOT_VALIDATED = "NOT_VALIDATED"
    """Implemented but not yet verified against an independent reference.

    Results with this status must never be presented as production-ready.
    """


class ModuleStatus(str, Enum):
    """Development status of an engine module, reported by the API."""

    AVAILABLE = "AVAILABLE"
    NOT_IMPLEMENTED = "NOT_IMPLEMENTED"
