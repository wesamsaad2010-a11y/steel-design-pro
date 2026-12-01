"""Second-order elastic analysis (P-Delta and P-delta) by geometric stiffness.

Each load combination is solved on its own (superposition does not hold):
(K + Kg(N)) u = F, with the axial forces N updated until they converge.
Frame members are subdivided into ``segments`` elements so that the member
curvature (P-delta) is represented; truss members carry axial force only and
are not subdivided.

This is a rigorous second-order elastic analysis in the sense of AISC 360-22
Appendix 7 / Chapter C only together with the stiffness reductions and
notional loads of the Direct Analysis Method, which the design phase adds.
Internal forces between subdivision points are found by statics on the
undeformed sub-element, and the analysis uses small rotations.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from steel_engine.analysis.elements import (
    Mat,
    MemberLoading,
    Vec,
    condense,
    geometric_stiffness,
    local_stiffness,
    string_geometric_stiffness,
)
from steel_engine.analysis.linear import (
    AnalysisError,
    CaseLoading,
    LinearResult,
    MemberProps,
    Solver,
    StructureModel,
    _applied,
    _dofs,
    assemble,
    build,
    case_loading,
    forces_at,
    local_deflection,
    set_stations,
)
from steel_engine.io.schema import ModelData
from steel_engine.model.elements import EndRelease, Member, Node
from steel_engine.model.loads import Combination, LoadCase, MemberLoad

SEGMENTS = 4
MAX_ITERATIONS = 30
TOLERANCE = 1e-6


@dataclass(frozen=True)
class SubMember:
    sub_index: int  # index of the sub-element in the subdivided structure
    x0: float  # start along the original member, mm
    length: float


def subdivide(model: ModelData, segments: int) -> tuple[ModelData, dict[int, list[SubMember]]]:
    """Model with frame members split into equal sub-elements."""
    nodes = {n.id: n for n in model.nodes}
    next_node = max(nodes) + 1
    next_member = max(m.id for m in model.members) + 1
    new_nodes: list[Node] = list(model.nodes)
    new_members: list[Member] = []
    pieces: dict[int, list[tuple[int, float, float]]] = {}  # orig id -> (new id, x0, len)
    for m in model.members:
        a, b = nodes[m.node_i], nodes[m.node_j]
        pa, pb = np.array([a.x, a.y, a.z]), np.array([b.x, b.y, b.z])
        length = float(np.linalg.norm(pb - pa))
        if m.element == "truss" or segments <= 1:
            new_members.append(m)
            pieces[m.id] = [(m.id, 0.0, length)]
            continue
        ids = [m.node_i]
        for k in range(1, segments):
            p = pa + (pb - pa) * k / segments
            new_nodes.append(Node(id=next_node, x=float(p[0]), y=float(p[1]), z=float(p[2])))
            ids.append(next_node)
            next_node += 1
        ids.append(m.node_j)
        seg = length / segments
        pieces[m.id] = []
        for k in range(segments):
            mid = m.id if k == 0 else next_member
            if k:
                next_member += 1
            new_members.append(
                m.model_copy(
                    update={
                        "id": mid,
                        "node_i": ids[k],
                        "node_j": ids[k + 1],
                        "release_i": m.release_i if k == 0 else EndRelease(),
                        "release_j": m.release_j if k == segments - 1 else EndRelease(),
                    }
                )
            )
            pieces[m.id].append((mid, k * seg, seg))
    cases = [_split_case(c, pieces) for c in model.load_cases]
    sub = model.model_copy(
        update={"nodes": new_nodes, "members": new_members, "load_cases": cases, "combinations": []}
    )
    order = {m.id: k for k, m in enumerate(new_members)}
    mapping = {
        orig: [SubMember(order[mid], x0, ln) for mid, x0, ln in parts]
        for orig, parts in pieces.items()
    }
    return sub, mapping


def _split_case(case: LoadCase, pieces: dict[int, list[tuple[int, float, float]]]) -> LoadCase:
    loads: list[MemberLoad] = []
    for ml in case.member_loads:
        parts = pieces[ml.member]
        if len(parts) == 1:
            loads.append(ml)
            continue
        total = sum(p[2] for p in parts)
        if ml.kind == "point":
            x = ml.x * total
            for mid, x0, ln in parts:
                if x0 - 1e-9 <= x <= x0 + ln + 1e-9:
                    loads.append(
                        ml.model_copy(update={"member": mid, "x": min(max((x - x0) / ln, 0), 1)})
                    )
                    break
            continue
        x1, x2 = ml.x1 * total, ml.x2 * total
        w2 = ml.w1 if ml.w2 is None else ml.w2
        for mid, x0, ln in parts:
            a, b = max(x1, x0), min(x2, x0 + ln)
            if b - a <= 1e-9:
                continue
            wa = ml.w1 + (w2 - ml.w1) * (a - x1) / (x2 - x1)
            wb = ml.w1 + (w2 - ml.w1) * (b - x1) / (x2 - x1)
            loads.append(
                ml.model_copy(
                    update={
                        "member": mid,
                        "x1": (a - x0) / ln,
                        "x2": (b - x0) / ln,
                        "w1": wa,
                        "w2": wb,
                    }
                )
            )
    return case.model_copy(update={"member_loads": loads})


def combine(sm: StructureModel, cases: dict[str, LoadCase], combo: Combination) -> CaseLoading:
    nodal = np.zeros(len(sm.node_ids) * 6)
    members: dict[int, MemberLoading] = {}
    for cid, f in combo.factors.items():
        cl = case_loading(sm, cases[cid])
        nodal += cl.nodal * f
        for k, ml in cl.members.items():
            members.setdefault(k, MemberLoading()).extend(ml.scaled(f))
    return CaseLoading(nodal, members)


_PINNED = {4, 5, 10, 11}  # both bending rotations released at both ends


def _k_local(mp: MemberProps, n_axial: float) -> Mat:
    k = local_stiffness(mp.e, mp.g, mp.a, mp.iy, mp.iz, mp.j_tor, mp.length)
    if _PINNED.issubset(mp.released):
        k += string_geometric_stiffness(n_axial, mp.length)
    else:
        k += geometric_stiffness(n_axial, mp.length, mp.a, mp.iy, mp.iz)
    kc, _ = condense(k, np.zeros(12), mp.released)
    return kc


@dataclass
class SecondOrderResult:
    result: LinearResult  # on the subdivided structure
    iterations: int
    amplification: float  # max |u2| / max |u1|
    loading: CaseLoading  # the loading solved, notional loads included


class UnstableError(AnalysisError):
    """Second-order solution impossible; ``axial`` holds the last axial forces
    of the (subdivided) members, tension positive."""

    def __init__(self, message: str, axial: list[float]) -> None:
        super().__init__(message)
        self.axial = axial


def _buckling_members(
    sm_orig: StructureModel,
    sm_sub: StructureModel,
    mapping: dict[int, list[SubMember]],
    axial: list[float],
) -> list[str]:
    """Original frame members whose compression exceeds 80 % of their own
    elastic (Euler) buckling load about the weaker axis, pinned ends."""
    out = []
    for mp in sm_orig.members:
        subs = mapping[mp.id]
        if len(subs) < 2:
            continue
        p = -min(axial[s.sub_index] for s in subs)
        sp = sm_sub.members[subs[0].sub_index]
        pe = np.pi**2 * sp.e * min(sp.iy, sp.iz) / mp.length**2
        if p > 0.8 * pe:
            out.append(f"member {mp.id} (P = {p / 1e3:.0f} kN, Pe = {pe / 1e3:.0f} kN)")
    return out


@dataclass(frozen=True)
class Notional:
    """Notional lateral loads N_i = ratio * Y_i (AISC 360-22 Eq. C2-1) at every
    node, with Y_i the gravity load at the node, in the horizontal direction
    (dx, dy)."""

    ratio: float
    dx: float
    dy: float


def notional_vector(f: Vec, notional: Notional) -> Vec:
    """Nodal notional loads for the load vector ``f`` (gravity = -fz)."""
    out = np.zeros_like(f)
    gravity = -f[2::6]
    out[0::6] = notional.ratio * notional.dx * gravity
    out[1::6] = notional.ratio * notional.dy * gravity
    return out


def solve_second_order(
    sm: StructureModel, cl: CaseLoading, combo_id: str, notional: Notional | None = None
) -> SecondOrderResult:
    first = Solver(sm)
    f, p_local = first.load_vector(cl)
    if notional is not None:
        nv = notional_vector(f, notional)
        f = f + nv
        cl = CaseLoading(cl.nodal + nv, cl.members)
    u = first.displacements([f])[0]
    u1 = float(np.max(np.abs(u[0::6] ** 2 + u[1::6] ** 2 + u[2::6] ** 2))) ** 0.5
    axial = _axial(sm, u, p_local, None)
    k_locals: list[Mat] = []
    for it in range(1, MAX_ITERATIONS + 1):
        k_locals = [_k_local(mp, n) for mp, n in zip(sm.members, axial, strict=True)]
        kg = assemble(sm.members, k_locals, len(sm.node_ids) * 6)
        try:
            solver = Solver(sm, kg)
        except AnalysisError:
            raise UnstableError(
                f"Second-order analysis of {combo_id} failed: the structure is unstable under "
                "these loads (the axial forces reach the elastic buckling load)",
                axial,
            ) from None
        u_new = solver.displacements([f])[0]
        new_axial = _axial(sm, u_new, p_local, k_locals)
        change = max(
            (abs(a - b) for a, b in zip(new_axial, axial, strict=True)), default=0.0
        ) / max(max((abs(a) for a in new_axial), default=0.0), 1.0)
        u, axial = u_new, new_axial
        if change < TOLERANCE:
            break
    else:
        raise AnalysisError(f"Second-order analysis of {combo_id} did not converge")
    result = solver.result(cl, u, f, p_local, k_locals, details=False)
    u2 = float(np.max(np.abs(u[0::6] ** 2 + u[1::6] ** 2 + u[2::6] ** 2))) ** 0.5
    return SecondOrderResult(result, it, u2 / u1 if u1 > 0 else 1.0, cl)


def _axial(
    sm: StructureModel, u: Vec, p_local: dict[int, Vec], k_locals: list[Mat] | None
) -> list[float]:
    out = []
    for k, mp in enumerate(sm.members):
        ul = mp.t @ u[_dofs(mp)]
        kl = mp.k_local if k_locals is None else k_locals[k]
        fe = kl @ ul - p_local.get(k, np.zeros(12))
        out.append((-fe[0] + fe[6]) / 2)  # tension positive, mean of both ends
    return out


def map_back(
    sm_orig: StructureModel,
    sm_sub: StructureModel,
    mapping: dict[int, list[SubMember]],
    res: LinearResult,
    cl_sub: CaseLoading,
) -> LinearResult:
    """Results on the original members and nodes."""
    keep = [sm_sub.index[nid] for nid in sm_orig.node_ids]
    dof = np.concatenate([np.arange(6 * k, 6 * k + 6) for k in keep])
    u = res.u[dof]
    reactions = res.reactions[dof]
    end_forces: list[Vec] = []
    stations: list[Mat] = []
    deflections: list[Mat] = []
    for mp in sm_orig.members:
        subs = mapping[mp.id]
        first, last = subs[0].sub_index, subs[-1].sub_index
        fe = np.concatenate([res.end_forces[first][:6], res.end_forces[last][6:]])
        end_forces.append(fe)
        xs = np.array([x for x, _ in mp.stations])
        wp = np.array([w for _, w in mp.stations])
        rows_f = np.zeros((len(xs), 6))
        rows_d = np.zeros((len(xs), 3))
        owner = np.array(
            [
                next((k for k, s in enumerate(subs) if x <= s.x0 + s.length + 1e-6), len(subs) - 1)
                for x in xs
            ]
        )
        for k, s in enumerate(subs):
            sel = owner == k
            if not sel.any():
                continue
            sp = sm_sub.members[s.sub_index]
            xl = np.clip(xs[sel] - s.x0, 0.0, s.length)
            loading = cl_sub.members.get(s.sub_index, MemberLoading())
            fe_s = res.end_forces[s.sub_index]
            ul = sp.t @ res.u[_dofs(sp)]
            rf = forces_at(sp, fe_s, loading, xl, wp[sel])
            rd = local_deflection(sp, ul, fe_s, loading, xl)
            # equilibrium of the deformed sub-element: the axial force acts
            # with a lever equal to the transverse displacement from end i
            n_axial = (-fe_s[0] + fe_s[6]) / 2
            rf[:, 4] += n_axial * (rd[:, 2] - ul[2])
            rf[:, 5] += n_axial * (rd[:, 1] - ul[1])
            rows_f[sel], rows_d[sel] = rf, rd
        stations.append(rows_f)
        deflections.append(rows_d)
    return LinearResult(u, reactions, end_forces, stations, deflections, res.applied)


def run_second_order(
    model: ModelData,
    combos: list[Combination],
    segments: int = SEGMENTS,
    *,
    stiffness_factor: float = 1.0,
    notional: list[Notional | None] | None = None,
    extra_stations: dict[int, list[float]] | None = None,
) -> tuple[StructureModel, list[tuple[Combination, LinearResult, int, float]]]:
    """Second-order results of each combination on the original members.

    ``stiffness_factor`` and ``notional`` (one entry per combination) apply
    the reduced stiffness and notional loads of the Direct Analysis Method."""
    sm_orig = build(model)
    sub, mapping = subdivide(model, segments)
    sm_sub = build(sub, stiffness_factor)
    cases = {c.id: c for c in sub.load_cases}
    orig_cases = [case_loading(sm_orig, c) for c in model.load_cases]
    set_stations(sm_orig, orig_cases, extra_stations)
    out = []
    for k, cb in enumerate(combos):
        cl_sub = combine(sm_sub, cases, cb)
        try:
            so = solve_second_order(
                sm_sub, cl_sub, cb.id, None if notional is None else notional[k]
            )
        except UnstableError as exc:
            names = _buckling_members(sm_orig, sm_sub, mapping, exc.axial)
            if names:
                raise UnstableError(
                    f"{exc}. Members near their own flexural buckling load (weak axis, "
                    f"stiffness used in the analysis): {', '.join(names)}. Use a stiffer "
                    "section or add bracing",
                    exc.axial,
                ) from None
            raise
        res = map_back(sm_orig, sm_sub, mapping, so.result, so.loading)
        res.applied = _applied(sm_sub, so.loading)
        out.append((cb, res, so.iterations, so.amplification))
    return sm_orig, out
