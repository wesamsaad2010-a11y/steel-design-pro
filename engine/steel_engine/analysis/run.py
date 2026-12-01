"""Run an analysis of a project model and package the results."""

from __future__ import annotations

from typing import Literal

import numpy as np
from pydantic import BaseModel, Field

from steel_engine.analysis.linear import (
    AnalysisError,
    LinearResult,
    Solver,
    StructureModel,
    build,
    case_loading,
    reaction_resultant,
    set_stations,
)
from steel_engine.analysis.second_order import SEGMENTS, run_second_order
from steel_engine.io.schema import ModelData

FIRST_ORDER_LABEL = (
    "First-order linear elastic analysis (equilibrium on the undeformed geometry; "
    "no P-Delta or P-delta effects)"
)
SECOND_ORDER_LABEL = (
    "Second-order elastic analysis of each combination (P-Delta and P-delta by geometric "
    "stiffness, frame members subdivided into {n} elements); load cases first-order. "
    "Nominal stiffness: the reductions and notional loads of the AISC Direct Analysis "
    "Method are not applied"
)
EQUILIBRIUM_TOL = 1e-6


def _r(v: float) -> float:
    return float(f"{v:.6g}")


class Equilibrium(BaseModel):
    applied: list[float] = Field(description="Fx, Fy, Fz (N), Mx, My, Mz (N mm) about the origin")
    reactions: list[float]
    residual_ratio: float
    ok: bool


class MemberResult(BaseModel):
    member: int
    forces: list[list[float]] = Field(description="Per station: N, Vy, Vz, T, My, Mz (N, N mm)")
    deflection: list[list[float]] = Field(description="Per station: local u, v, w (mm)")


class ResultSet(BaseModel):
    id: str
    name: str = ""
    kind: Literal["case", "combination"]
    method: Literal["LRFD", "ASD"] | None = None
    factors: dict[str, float] | None = None
    displacements: list[list[float]] = Field(
        description="Per node: id, ux, uy, uz (mm), rx, ry, rz (rad)"
    )
    reactions: list[list[float]] = Field(description="Per supported node: id, Fx..Mz")
    members: list[MemberResult]
    equilibrium: Equilibrium
    max_displacement: list[float] = Field(description="node id, resultant translation (mm)")
    second_order: bool = False
    iterations: int | None = None
    amplification: float | None = Field(
        default=None, description="Max second-order / first-order translation"
    )


class MemberStations(BaseModel):
    member: int
    length: float
    stations: list[float] = Field(description="Distance from end i (mm)")
    local_axes: list[list[float]] = Field(description="Rows: local x, y, z in global axes")


class AnalysisResults(BaseModel):
    analysis: Literal["first_order_linear", "second_order_elastic"] = "first_order_linear"
    label: str = FIRST_ORDER_LABEL
    status: Literal["VALIDATED", "NOT_VALIDATED"]
    warnings: list[str]
    auto_restrained: list[str]
    members: list[MemberStations]
    cases: list[ResultSet]
    combinations: list[ResultSet]


# Set True once the solver benchmarks in the test suite are accepted.
LINEAR_VERIFIED = True


def run_linear(model: ModelData) -> AnalysisResults:
    return run_analysis(model, second_order=False)


def run_analysis(
    model: ModelData, *, second_order: bool = False, segments: int = SEGMENTS
) -> AnalysisResults:
    """Load cases are always solved first-order (they are only components).
    Combinations are superposed (first-order) or solved one by one with
    second-order effects."""
    sm = build(model)
    loadings = {c.id: case_loading(sm, c) for c in model.load_cases}
    if not loadings:
        raise AnalysisError("The model has no load cases")
    set_stations(sm, list(loadings.values()))
    solver = Solver(sm)
    raw = dict(zip(loadings, solver.solve_all(list(loadings.values())), strict=True))
    cases = [_package(sm, raw[c.id], c.id, c.name, "case") for c in model.load_cases]
    combos: list[ResultSet] = []
    if second_order:
        _, solved = run_second_order(model, list(model.combinations), segments)
        for cb, res2, iterations, amp in solved:
            rs = _package(sm, res2, cb.id, cb.name, "combination", moments=False)
            rs.method, rs.factors = cb.method, dict(cb.factors)
            rs.second_order, rs.iterations, rs.amplification = True, iterations, _r(amp)
            combos.append(rs)
    for cb in [] if second_order else model.combinations:
        total: LinearResult | None = None
        for cid, f in cb.factors.items():
            part = raw[cid].scaled(f)
            total = part if total is None else total.add(part)
        if total is not None:
            rs = _package(sm, total, cb.id, cb.name, "combination")
            rs.method, rs.factors = cb.method, dict(cb.factors)
            combos.append(rs)
    warnings = list(sm.warnings)
    if sm.auto_restrained:
        warnings.append(
            f"{len(sm.auto_restrained)} degrees of freedom without stiffness were restrained "
            "automatically (for example rotations at truss-only joints)"
        )
    return AnalysisResults(
        analysis="second_order_elastic" if second_order else "first_order_linear",
        label=SECOND_ORDER_LABEL.format(n=segments) if second_order else FIRST_ORDER_LABEL,
        status="VALIDATED" if LINEAR_VERIFIED else "NOT_VALIDATED",
        warnings=warnings,
        auto_restrained=sm.auto_restrained,
        members=[
            MemberStations(
                member=mp.id,
                length=_r(mp.length),
                stations=[_r(x) for x, _ in mp.stations],
                local_axes=[[_r(v) for v in row] for row in mp.r],
            )
            for mp in sm.members
        ],
        cases=cases,
        combinations=combos,
    )


def _package(
    sm: StructureModel,
    res: LinearResult,
    rid: str,
    name: str,
    kind: Literal["case", "combination"],
    *,
    moments: bool = True,
) -> ResultSet:
    """``moments=False``: second-order results satisfy equilibrium on the
    deformed geometry, so only the force resultants are compared."""
    disp = res.u.reshape(-1, 6)
    trans = np.linalg.norm(disp[:, :3], axis=1)
    worst = int(np.argmax(trans))
    supported = {s.node for s in sm.model.supports}
    reac = res.reactions.reshape(-1, 6)
    applied = res.applied
    reactions = reaction_resultant(sm, res)
    scale = max(float(np.max(np.abs(applied[:3]))), float(np.max(np.abs(reactions[:3]))), 1.0)
    lever = float(np.max(np.abs(sm.coords))) or 1.0
    resid = float(np.max(np.abs(applied[:3] + reactions[:3]))) / scale
    if moments:
        resid = max(resid, float(np.max(np.abs(applied[3:] + reactions[3:]))) / (scale * lever))
    return ResultSet(
        id=rid,
        name=name,
        kind=kind,
        displacements=[
            [float(nid), *(_r(v) for v in disp[k])] for k, nid in enumerate(sm.node_ids)
        ],
        reactions=[
            [float(nid), *(_r(v) for v in reac[k])]
            for k, nid in enumerate(sm.node_ids)
            if nid in supported
        ],
        members=[
            MemberResult(
                member=mp.id,
                forces=[[_r(v) for v in row] for row in res.stations[k]],
                deflection=[[_r(v) for v in row] for row in res.deflection[k]],
            )
            for k, mp in enumerate(sm.members)
        ],
        equilibrium=Equilibrium(
            applied=[_r(v) for v in applied],
            reactions=[_r(v) for v in reactions],
            residual_ratio=float(f"{resid:.3g}"),
            ok=resid < EQUILIBRIUM_TOL,
        ),
        max_displacement=[float(sm.node_ids[worst]), _r(float(trans[worst]))],
    )
