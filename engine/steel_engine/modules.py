"""Engine module registry: what exists and in which phase the rest arrives.

The API and the app show this list so that unimplemented capabilities are
always visible, never hidden.
"""

from __future__ import annotations

from dataclasses import dataclass

from steel_engine.core.status import ModuleStatus


@dataclass(frozen=True)
class EngineModule:
    key: str
    name: str
    phase: int
    status: ModuleStatus


MODULES: tuple[EngineModule, ...] = (
    EngineModule("projects", "Project data management", 1, ModuleStatus.AVAILABLE),
    EngineModule("modelling", "Structural modelling", 2, ModuleStatus.NOT_IMPLEMENTED),
    EngineModule("sections", "Section database", 2, ModuleStatus.NOT_IMPLEMENTED),
    EngineModule("loads", "Load calculation (ASCE 7-22)", 3, ModuleStatus.NOT_IMPLEMENTED),
    EngineModule("analysis", "Structural analysis", 4, ModuleStatus.NOT_IMPLEMENTED),
    EngineModule("design", "Steel member design (AISC 360-22)", 5, ModuleStatus.NOT_IMPLEMENTED),
    EngineModule("connections", "Connection design", 6, ModuleStatus.NOT_IMPLEMENTED),
    EngineModule("drawings", "Drawing generation", 7, ModuleStatus.NOT_IMPLEMENTED),
    EngineModule("reports", "PDF reports", 8, ModuleStatus.NOT_IMPLEMENTED),
    EngineModule("qa", "Validation and QA", 9, ModuleStatus.NOT_IMPLEMENTED),
)
