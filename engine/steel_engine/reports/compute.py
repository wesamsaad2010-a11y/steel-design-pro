"""Everything the report prints, computed from the saved project document.

Each calculation is re-run here with the engine (nothing is read from cached
results), and a calculation that cannot run is recorded with its reason so
that the report says so instead of leaving the section out.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from pydantic import ValidationError

from steel_engine import __version__
from steel_engine.analysis.linear import AnalysisError
from steel_engine.analysis.run import AnalysisResults, run_analysis
from steel_engine.coldformed.purlin import PurlinError, PurlinInput, PurlinResult, design_purlin
from steel_engine.connections.common import ConnectionError, ConnectionResult
from steel_engine.design.members import DesignError, DesignResults, run_design
from steel_engine.design.serviceability import ServiceabilityLimits
from steel_engine.drawings.catalogue import DrawingInfo, catalogue
from steel_engine.drawings.context import Context, build_context, saved
from steel_engine.drawings.details import DETAILS, app_inputs
from steel_engine.io.schema import ProjectFile
from steel_engine.model.checks import ModelIssue, check_model
from steel_engine.sections.aisc import SectionDatabaseMissing
from steel_engine.sections.resolve import SectionNotFound

SURFACES = (("roof", "Roof purlin"), ("wall", "Wall girt"))


@dataclass
class PurlinItem:
    surface: str
    title: str
    inputs: PurlinInput | None
    result: PurlinResult | None
    error: str = ""


@dataclass
class ConnectionItem:
    key: str
    title: str
    detail: str  # drawing number of the typical detail
    inputs: Any
    result: ConnectionResult | None
    error: str = ""


@dataclass
class ReportData:
    doc: ProjectFile
    ctx: Context
    engine_version: str
    issues: list[ModelIssue]
    analysis: AnalysisResults | None
    analysis_error: str
    design: DesignResults | None
    design_error: str
    limits: ServiceabilityLimits
    purlins: list[PurlinItem]
    connections: list[ConnectionItem]
    drawings: list[DrawingInfo]
    warnings: list[str] = field(default_factory=list)

    @property
    def method(self) -> Literal["LRFD", "ASD"]:
        return "ASD" if self.doc.codes.method.value == "ASD" else "LRFD"


def default_purlin_inputs(surface: str) -> dict[str, Any]:
    """The app's form defaults, completed by the saved block
    (mobile/lib/features/coldformed/purlin_page.dart, defaultPurlinInputs)."""
    roof = surface == "roof"
    return {
        "kind": "cf_lipped_z" if roof else "cf_lipped_c",
        "D": 200.0, "B": 70.0, "lip": 20.0, "t": 2.0, "R": 3.0,
        "material": "A653-SS50-1", "span": 6000.0, "spacing": 1500.0, "slope_deg": 0.0,
        "dead_kpa": 0.10 if roof else 0.0, "live_kpa": 0.57 if roof else 0.0,
        "wind_in_kpa": 0.0, "wind_out_kpa": 0.0, "bridging": 1, "r_method": False,
        "insulation_mm": 0.0, "deflection_live": 180.0, "deflection_wind": 150.0,
        "wind_factor": 1.0,
    }  # fmt: skip


def purlin_request(surface: str, saved_inputs: dict[str, Any], method: str) -> dict[str, Any]:
    """The design input of a saved purlin block, as the app builds it
    (mobile/lib/features/coldformed/purlin_page.dart, purlinRequest)."""
    roof = surface == "roof"
    inputs = {**default_purlin_inputs(surface), **saved_inputs}
    return {
        "member": "purlin" if roof else "girt",
        "section": {
            "kind": inputs["kind"],
            "id": "P1",
            **{k: inputs[k] for k in ("D", "B", "lip", "t", "R")},
        },
        "material": inputs["material"],
        "span": inputs["span"],
        "spacing": inputs["spacing"],
        "slope_deg": inputs.get("slope_deg", 0.0) if roof else 0.0,
        "dead_kpa": inputs.get("dead_kpa", 0.0),
        "live_kpa": inputs.get("live_kpa", 0.0) if roof else 0.0,
        "wind_in_kpa": inputs.get("wind_in_kpa", 0.0),
        "wind_out_kpa": inputs.get("wind_out_kpa", 0.0),
        "bridging": inputs.get("bridging", 0),
        "r_method": inputs.get("r_method", False),
        "insulation_mm": inputs.get("insulation_mm", 0.0) if inputs.get("r_method") else 0.0,
        "method": method,
        "deflection_live": inputs.get("deflection_live", 180.0),
        "deflection_wind": inputs.get("deflection_wind", 150.0),
        "wind_factor": inputs.get("wind_factor", 1.0),
    }


def _first_line(exc: Exception) -> str:
    return str(exc).splitlines()[0] if str(exc) else type(exc).__name__


def _limits(doc: ProjectFile) -> tuple[ServiceabilityLimits, str]:
    try:
        return ServiceabilityLimits.model_validate(doc.settings.serviceability or {}), ""
    except ValidationError as exc:
        return ServiceabilityLimits(), f"Saved serviceability limits are not valid: {exc}"


def compute(doc: ProjectFile, date: str | None = None) -> ReportData:
    ctx = build_context(doc, date)
    model = doc.model
    warnings = list(ctx.warnings)
    issues = check_model(
        list(model.nodes),
        list(model.members),
        list(model.supports),
        {s.id for s in model.sections},
        {m.id for m in model.materials} | {m.material for m in model.members if m.material},
    )
    limits, err = _limits(doc)
    if err:
        warnings.append(err + " The default limits are used.")
    method: Literal["LRFD", "ASD"] = "ASD" if doc.codes.method.value == "ASD" else "LRFD"

    analysis: AnalysisResults | None = None
    analysis_error = ""
    design: DesignResults | None = None
    design_error = ""
    blocking = [i for i in issues if i.severity == "error"]
    if not model.members:
        analysis_error = design_error = "The model has no members."
    elif blocking:
        analysis_error = design_error = "The model has errors: " + "; ".join(
            i.message for i in blocking
        )
    else:
        try:
            analysis = run_analysis(model, second_order=False)
        except (AnalysisError, SectionNotFound, SectionDatabaseMissing, ValueError) as exc:
            analysis_error = _first_line(exc)
        try:
            design = run_design(model, method, limits=limits)
        except (DesignError, AnalysisError, SectionNotFound, SectionDatabaseMissing,
                ValueError) as exc:  # fmt: skip
            design_error = _first_line(exc)

    purlins: list[PurlinItem] = []
    for surface, title in SURFACES:
        block = saved(doc, "purlins", surface)
        if block is None:
            continue
        req = (
            {"member": "purlin" if surface == "roof" else "girt", **block, "method": method}
            if isinstance(block.get("section"), dict)  # stored as the design input itself
            else purlin_request(surface, block, method)
        )
        try:
            inp = PurlinInput.model_validate(req)
        except (ValidationError, KeyError) as exc:
            purlins.append(PurlinItem(surface, title, None, None, f"Saved inputs not valid: "
                                      f"{_first_line(exc)}"))  # fmt: skip
            continue
        try:
            purlins.append(PurlinItem(surface, title, inp, design_purlin(inp)))
        except (PurlinError, ValueError) as exc:
            purlins.append(PurlinItem(surface, title, inp, None, _first_line(exc)))

    connections: list[ConnectionItem] = []
    for d in DETAILS:
        block = saved(doc, "connections", d.key)
        if block is None:
            continue
        title = d.title.replace("Typical ", "").capitalize()
        try:
            inp = d.model.model_validate(app_inputs(block, method))
        except (ValidationError, ValueError) as exc:
            connections.append(ConnectionItem(d.key, title, d.number, None, None,
                                              f"Saved inputs not valid: {_first_line(exc)}"))  # fmt: skip
            continue
        try:
            connections.append(ConnectionItem(d.key, title, d.number, inp, d.design(inp)))
        except (ConnectionError, ValueError) as exc:
            connections.append(ConnectionItem(d.key, title, d.number, inp, None,
                                              _first_line(exc)))  # fmt: skip

    return ReportData(
        doc=doc,
        ctx=ctx,
        engine_version=__version__,
        issues=issues,
        analysis=analysis,
        analysis_error=analysis_error,
        design=design,
        design_error=design_error,
        limits=limits,
        purlins=purlins,
        connections=connections,
        drawings=catalogue(doc),
        warnings=warnings,
    )
