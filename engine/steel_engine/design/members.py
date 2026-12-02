"""Member design to AISC 360-22 with the Direct Analysis Method.

Steps:

1. Required strengths from a second-order elastic analysis of every
   combination (Section C2.1) with
   * reduced stiffness 0.8 E (and 0.8 G) for all members (C2.3(a), applied
     to all members as permitted), with tau_b = 1.0 for all members together
     with the additional notional load 0.001 alpha Y_i of C2.3(c);
   * notional loads 0.002 alpha Y_i (Eq. C2-1) in every combination (allowed
     for all combinations by C2.2b(d)), so 0.003 alpha Y_i in total, at every
     node in proportion to its gravity load; for gravity-only combinations in
     each horizontal direction separately, otherwise in the direction of the
     lateral load;
   * for ASD the analysis is run at 1.6 times the ASD combinations and the
     results are divided by 1.6 (C2.1(d)), so alpha is in the load level.
2. Available strengths with K = 1 (Section C3): buckling lengths and unbraced
   lengths from the member design inputs (default: member length).
3. Checks at every result station of every combination: axial force,
   flexure about both axes (Cb per unbraced segment, Eq. F1-1), shear in both
   directions and combined force (H1.1 / H1.2).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Literal

import numpy as np
from pydantic import BaseModel, Field

from steel_engine.analysis.linear import StructureModel, _applied, build, case_loading
from steel_engine.analysis.second_order import SEGMENTS, Notional, run_second_order
from steel_engine.design import aisc360 as A
from steel_engine.design.serviceability import (
    DeflectionCheck,
    ServiceabilityLimits,
    check_serviceability,
)
from steel_engine.io.schema import ModelData
from steel_engine.materials import material_by_id
from steel_engine.model.design import MemberDesignParams
from steel_engine.model.elements import Material, Member
from steel_engine.model.loads import Combination, LoadType
from steel_engine.sections.resolve import SectionNotFound, resolve

STIFFNESS_FACTOR = 0.8  # C2.3(a)
NOTIONAL_RATIO = 0.002 + 0.001  # Eq. C2-1 plus C2.3(c)
ASD_FACTOR = 1.6  # C2.1(d)
RATIO_TOL = 1e-9

DAM_LABEL = (
    "Direct Analysis Method (AISC 360-22 Chapter C): second-order elastic analysis with "
    "0.8 E and 0.8 G for all members (C2.3(a)) and tau_b = 1.0 with the additional notional "
    "load 0.001 alpha Y_i (C2.3(c)); notional loads 0.002 alpha Y_i (Eq. C2-1) in every "
    "combination; K = 1 (C3)"
)

Status = Literal["PASS", "FAIL", "NOT_IMPLEMENTED", "ERROR"]


class Check(BaseModel):
    name: str = Field(description="tension, compression, flexure_major, ...")
    clause: str
    limit_state: str
    ratio: float
    demand: float = Field(description="Required strength (N or N mm)")
    capacity: float = Field(description="Available strength (N or N mm)")
    combination: str
    x: float = Field(description="Station from end i, mm")
    details: dict[str, float] = Field(default_factory=dict)
    notes: list[str] = Field(default_factory=list)


class MemberDesign(BaseModel):
    member: int
    role: str
    section: str
    material: str
    length: float
    status: Status
    ratio: float | None = None
    governing: str | None = None
    checks: list[Check] = Field(default_factory=list)
    lengths: dict[str, float] = Field(
        default_factory=dict, description="Lcx, Lcy, Lcz, Lb+z, Lb-z used (mm)"
    )
    notes: list[str] = Field(default_factory=list)


class DesignVariant(BaseModel):
    id: str
    combination: str
    notional: list[float] = Field(description="Notional load direction (dx, dy)")
    iterations: int
    amplification: float


class DesignResults(BaseModel):
    method: Literal["LRFD", "ASD"]
    label: str = DAM_LABEL
    status: Literal["VALIDATED", "NOT_VALIDATED"]
    warnings: list[str]
    variants: list[DesignVariant]
    members: list[MemberDesign]
    limits: ServiceabilityLimits
    serviceability: list[DeflectionCheck]


class DesignError(ValueError):
    pass


@dataclass
class _Worst:
    check: Check | None = None

    def offer(self, check: Check) -> None:
        if self.check is None or check.ratio > self.check.ratio:
            self.check = check


def _lateral(model: ModelData, combo: Combination) -> bool:
    types = {c.id: c.type for c in model.load_cases}
    return any(
        types.get(cid) in (LoadType.WIND, LoadType.SEISMIC) and f != 0
        for cid, f in combo.factors.items()
    )


def dam_variants(
    model: ModelData, combos: list[Combination], sm: StructureModel
) -> list[tuple[Combination, Combination, Notional]]:
    """(original combination, analysed combination, notional loads) per run."""
    loadings = {c.id: case_loading(sm, c) for c in model.load_cases}
    out = []
    for cb in combos:
        scale = ASD_FACTOR if cb.method == "ASD" else 1.0
        dirs: list[tuple[float, float, str]] = []
        if _lateral(model, cb):
            total = np.zeros(6)
            for cid, f in cb.factors.items():
                total += f * _applied(sm, loadings[cid])
            fx, fy = total[0], total[1]
            if abs(fx) >= abs(fy) and fx != 0:
                dirs.append((math.copysign(1, fx), 0.0, ""))
            elif fy != 0:
                dirs.append((0.0, math.copysign(1, fy), ""))
        if not dirs:
            dirs = [(1.0, 0.0, " N+X"), (-1.0, 0.0, " N-X")]
            if model.plane != "XZ":
                dirs += [(0.0, 1.0, " N+Y"), (0.0, -1.0, " N-Y")]
        for dx, dy, suffix in dirs:
            run = cb.model_copy(
                update={
                    "id": cb.id + suffix,
                    "factors": {k: v * scale for k, v in cb.factors.items()},
                }
            )
            out.append((cb, run, Notional(NOTIONAL_RATIO, dx, dy)))
    return out


def _material(model: ModelData, mid: str | None) -> Material | None:
    custom = {m.id: m for m in model.materials}
    return custom.get(mid or "") or material_by_id(mid or "")


def _cb_segments(
    xs: np.ndarray, m: np.ndarray, length: float, lb: float, cantilever: bool = False
) -> list[tuple[float, float, float]]:
    """Unbraced segments (a, b, Cb) for a flange with unbraced length lb.

    Eq. F1-1 needs both ends of the segment braced; for a cantilever with an
    unbraced free end Cb = 1.0 (F1(c)), taken here for the whole member."""
    n = max(1, math.ceil(length / lb - 1e-9))
    seg = length / n
    out = []
    for k in range(n):
        a, b = k * seg, (k + 1) * seg
        q = np.interp([a + seg / 4, a + seg / 2, a + 3 * seg / 4], xs, m)
        inside = m[(xs >= a - 1e-6) & (xs <= b + 1e-6)]
        ends = np.interp([a, b], xs, m)
        m_max = float(np.max(np.abs(np.concatenate([inside, ends, q]))))
        out.append((a, b, 1.0 if cantilever else A.cb(m_max, q[0], q[1], q[2])))
    return out


def design_member(
    member: Member,
    props_length: float,
    xs: np.ndarray,
    results: list[tuple[str, np.ndarray]],
    model: ModelData,
    params: MemberDesignParams | None,
    method: Literal["LRFD", "ASD"],
    cantilever: bool = False,
) -> MemberDesign:
    """Design one member from its station forces in every analysed combination.

    ``results``: (combination id, forces[n_stations, 6] = N, Vy, Vz, T, My, Mz).
    """
    sections = {s.id: s for s in model.sections}
    mat = _material(model, member.material)
    base: dict[str, Any] = {
        "member": member.id,
        "role": member.role.value,
        "section": member.section or "",
        "material": member.material or "",
        "length": props_length,
    }
    if mat is None or member.section not in sections:
        return MemberDesign(**base, status="ERROR", notes=["Section or material missing"])
    try:
        props = resolve(sections[member.section])
    except SectionNotFound as exc:
        return MemberDesign(**base, status="ERROR", notes=[str(exc)])
    base["section"] = props.designation
    E, G, Fy = mat.E, mat.G, mat.Fy
    p = params or MemberDesignParams(member=member.id)
    L = props_length
    lcx = p.lc_major or L
    lcy = p.lc_minor or L
    lcz = p.lc_torsion or lcy
    lb_pos = p.lb_pos or L
    lb_neg = p.lb_neg or L
    lengths = {"Lcx": lcx, "Lcy": lcy, "Lcz": lcz, "Lb+z": lb_pos, "Lb-z": lb_neg}
    notes: list[str] = []
    if cantilever:
        notes.append("Free end not supported or connected: cantilever, Cb = 1.0 (F1(c))")
    tension = A.tension_yielding(props.A, Fy)
    try:
        sec = A.i_section(props)
    except A.DesignNotSupported as exc:
        sec = None
        notes.append(str(exc))
    if sec is not None and sec.h_assumed:
        notes.append(
            "Web height h taken as d - 2tf (the section file has no h/tw); re-import the "
            "AISC database for the tabulated value"
        )

    def avail(s: A.Strength) -> float:
        return s.available(method)

    worst = {k: _Worst() for k in (
        "tension", "compression", "flexure_major", "flexure_minor",
        "shear_major", "shear_minor", "combined",
    )}  # fmt: skip

    def check(name: str, s: A.Strength, demand: float, cid: str, x: float) -> Check:
        cap = avail(s)
        return Check(
            name=name,
            clause=s.clause,
            limit_state=s.limit_state,
            ratio=abs(demand) / cap if cap > 0 else math.inf,
            demand=abs(demand),
            capacity=cap,
            combination=cid,
            x=x,
            details={k: float(f"{v:.6g}") for k, v in s.details.items()},
            notes=list(s.notes),
        )

    unsupported = False
    if sec is not None:
        comp = A.compression(sec, E, G, Fy, lcx, lcy, lcz)
        minor = A.flexure_minor(sec, E, Fy)
        v_major = A.shear_major(sec, E, Fy)
        v_minor = A.shear_minor(sec, E, Fy)
        cache: dict[tuple[float, float], A.Strength] = {}

        def major(lb: float, cbv: float) -> A.Strength:
            key = (round(lb, 3), round(cbv, 4))
            if key not in cache:
                cache[key] = A.flexure_major(sec, E, Fy, lb, cbv)  # type: ignore[arg-type]
            return cache[key]

    for cid, f in results:
        n, vy, vz, my, mz = f[:, 0], f[:, 1], f[:, 2], f[:, 4], f[:, 5]
        k_t = int(np.argmax(n))
        if n[k_t] > 0:
            worst["tension"].offer(check("tension", tension, n[k_t], cid, float(xs[k_t])))
        if sec is None:
            if np.any(n < 0) or np.any(
                np.abs(f[:, 1:]) > 1e-6 * max(1.0, float(np.max(np.abs(n))))
            ):
                unsupported = True
            continue
        k_c = int(np.argmin(n))
        if n[k_c] < 0:
            worst["compression"].offer(check("compression", comp, n[k_c], cid, float(xs[k_c])))
        for name, s, arr in (("shear_major", v_major, vz), ("shear_minor", v_minor, vy)):
            k = int(np.argmax(np.abs(arr)))
            worst[name].offer(check(name, s, arr[k], cid, float(xs[k])))
        k = int(np.argmax(np.abs(mz)))
        worst["flexure_minor"].offer(check("flexure_minor", minor, mz[k], cid, float(xs[k])))
        # major-axis strength at each station from the compression flange's segment
        segs = {
            1: _cb_segments(xs, my, L, lb_pos, cantilever),  # My > 0: +z in compression
            -1: _cb_segments(xs, my, L, lb_neg, cantilever),
        }
        lbs = {1: lb_pos, -1: lb_neg}
        mc = np.zeros(len(xs))
        mcs: list[A.Strength] = []
        for i, x in enumerate(xs):
            sign = 1 if my[i] >= 0 else -1
            cands = [
                major(min(lbs[sign], L), cbv)
                for a, b, cbv in segs[sign]
                if a - 1e-6 <= x <= b + 1e-6
            ]
            s = min(cands, key=avail)
            mcs.append(s)
            mc[i] = avail(s)
        ratios = np.abs(my) / mc
        k = int(np.argmax(ratios))
        worst["flexure_major"].offer(check("flexure_major", mcs[k], my[k], cid, float(xs[k])))
        # combined force, H1.1 (compression) or H1.2 (tension) at every station
        pc_c, pc_t, mcy = avail(comp), avail(tension), avail(minor)
        best: tuple[float, int, str] = (-1.0, 0, "")
        for i in range(len(xs)):
            pc = pc_t if n[i] > 0 else pc_c
            r, eq = A.interaction(n[i], pc, my[i], mc[i], mz[i], mcy)
            if r > best[0]:
                best = (r, i, eq)
        r, i, eq = best
        clause = ("H1.2" if n[i] > 0 else "H1.1") + f", Eq. {eq}"
        worst["combined"].offer(
            Check(
                name="combined",
                clause=clause,
                limit_state="axial force and flexure",
                ratio=r,
                demand=r,
                capacity=1.0,
                combination=cid,
                x=float(xs[i]),
                details={
                    "Pr": float(f"{abs(n[i]):.6g}"),
                    "Pc": float(f"{pc_t if n[i] > 0 else pc_c:.6g}"),
                    "Mrx": float(f"{abs(my[i]):.6g}"),
                    "Mcx": float(f"{mc[i]:.6g}"),
                    "Mry": float(f"{abs(mz[i]):.6g}"),
                    "Mcy": float(f"{mcy:.6g}"),
                },
                notes=["Cb is not increased for axial tension (H1.2), conservative"]
                if n[i] > 0
                else [],
            )
        )
    checks = [w.check for w in worst.values() if w.check is not None]
    if unsupported:
        notes.append(
            "Compression, flexure and shear of this shape are not implemented yet: the member "
            "is NOT checked for them"
        )
    if not checks and not unsupported:
        return MemberDesign(**base, status="PASS", ratio=0.0, lengths=lengths, notes=notes)
    gov = max(checks, key=lambda c: c.ratio) if checks else None
    if gov is not None and gov.ratio > 1 + RATIO_TOL:
        status: Status = "FAIL"
    elif unsupported:
        status = "NOT_IMPLEMENTED"
    else:
        status = "PASS"
    return MemberDesign(
        **base,
        status=status,
        ratio=None if gov is None else float(f"{gov.ratio:.4g}"),
        governing=None if gov is None else gov.name,
        checks=checks,
        lengths=lengths,
        notes=notes,
    )


def run_design(
    model: ModelData,
    method: Literal["LRFD", "ASD"],
    segments: int = SEGMENTS,
    limits: ServiceabilityLimits | None = None,
) -> DesignResults:
    combos = [c for c in model.combinations if c.method == method]
    if not combos:
        raise DesignError(f"The model has no {method} load combinations")
    sm = build(model)
    variants = dam_variants(model, combos, sm)
    params = {p.member: p for p in model.member_design}
    extra: dict[int, list[float]] = {}
    for mp in sm.members:
        p = params.get(mp.id)
        pts: list[float] = []
        for lb in {p.lb_pos if p else None, p.lb_neg if p else None, mp.length}:
            lb = min(lb or mp.length, mp.length)
            n = max(1, math.ceil(mp.length / lb - 1e-9))
            pts += [mp.length * q / (4 * n) for q in range(4 * n + 1)]  # Cb quarter points
        extra[mp.id] = pts
    sm, solved = run_second_order(
        model,
        [v[1] for v in variants],
        segments,
        stiffness_factor=STIFFNESS_FACTOR,
        notional=[v[2] for v in variants],
        extra_stations=extra,
    )
    per_member: dict[int, list[tuple[str, np.ndarray]]] = {mp.id: [] for mp in sm.members}
    runs: list[DesignVariant] = []
    for (orig, run, nt), (_, res, iterations, amp) in zip(variants, solved, strict=True):
        if orig.method == "ASD":
            res = res.scaled(1 / ASD_FACTOR)
        for k, mp in enumerate(sm.members):
            per_member[mp.id].append((run.id, res.stations[k]))
        runs.append(
            DesignVariant(
                id=run.id,
                combination=orig.id,
                notional=[nt.dx, nt.dy],
                iterations=iterations,
                amplification=float(f"{amp:.6g}"),
            )
        )
    members = {m.id: m for m in model.members}
    degree: dict[int, int] = {}
    for m in model.members:
        for nd in (m.node_i, m.node_j):
            degree[nd] = degree.get(nd, 0) + 1
    supported = {s.node for s in model.supports}

    def free(nd: int) -> bool:
        return degree.get(nd, 0) == 1 and nd not in supported

    out = []
    for mp in sm.members:
        xs = np.array([x for x, _ in mp.stations])
        m = members[mp.id]
        out.append(
            design_member(
                m,
                mp.length,
                xs,
                per_member[mp.id],
                model,
                params.get(mp.id),
                method,
                cantilever=free(m.node_i) or free(m.node_j),
            )
        )
    warnings = list(sm.warnings)
    used = {cid for c in combos for cid, f in c.factors.items() if f}
    unvalidated = sorted(c.id for c in model.load_cases if c.id in used and c.status != "VALIDATED")
    if unvalidated:
        warnings.append(
            "Load cases used by the combinations are NOT VALIDATED: " + ", ".join(unvalidated)
        )
    if not A.AISC360_VERIFIED:
        warnings.append(
            "The AISC 360-22 equations have not yet been checked against the text of the "
            "specification: all design results are NOT VALIDATED"
        )
    status: Literal["VALIDATED", "NOT_VALIDATED"] = (
        "VALIDATED" if A.AISC360_VERIFIED and not unvalidated else "NOT_VALIDATED"
    )
    limits = limits or ServiceabilityLimits()
    return DesignResults(
        method=method,
        status=status,
        warnings=warnings,
        variants=runs,
        members=out,
        limits=limits,
        serviceability=check_serviceability(model, limits),
    )
