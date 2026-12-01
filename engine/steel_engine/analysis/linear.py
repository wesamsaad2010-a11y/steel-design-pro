"""Linear elastic, first-order static analysis of 3D frames and trusses.

Direct stiffness method. Equilibrium is formed on the undeformed geometry:
this is a FIRST-ORDER analysis. It includes neither P-Delta nor P-delta
effects, which AISC 360-22 Chapter C requires for stability design; those are
added by the second-order analysis (``steel_engine.analysis.second_order``).

Results of the load combinations are superpositions of the load case results,
which is exact for a linear first-order analysis only.

Assumptions: Euler-Bernoulli members (no shear deformation), gross section
properties about the geometric axes of the section (product of inertia and
the shear-centre offset of unsymmetric sections are ignored and reported),
rigid joints unless released, supports rigid.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np
import scipy.sparse as sp
from numpy.typing import NDArray
from scipy.sparse.linalg import splu

from steel_engine.analysis.elements import (
    DistributedLoad,
    Mat,
    MemberLoading,
    PointLoad,
    Vec,
    condense,
    equivalent_loads,
    local_axes,
    local_stiffness,
    transformation,
)
from steel_engine.io.schema import ModelData
from steel_engine.materials import material_by_id
from steel_engine.model.elements import Member, Node
from steel_engine.model.loads import LoadCase, MemberLoad
from steel_engine.sections.resolve import SectionNotFound, resolve

G_ACC = 9.80665e-3  # g / 1000: A [mm^2] * 1e-6 * rho [kg/m^3] * g [m/s^2] = N/m -> N/mm
DOF_NAMES = ("ux", "uy", "uz", "rx", "ry", "rz")
STATIONS = 11  # equally spaced result stations per member, ends included
_GAUSS3 = np.polynomial.legendre.leggauss(3)


class AnalysisError(ValueError):
    pass


@dataclass
class MemberProps:
    id: int
    i: int  # node index
    j: int
    length: float
    r: Mat
    t: Mat
    e: float
    g: float
    a: float
    iy: float
    iz: float
    j_tor: float
    w_self: float  # self-weight, N/mm
    released: list[int]
    k_local: Mat  # condensed, local
    stations: list[tuple[float, bool]] = field(default_factory=list)  # (x, include point at x)


@dataclass
class StructureModel:
    model: ModelData
    node_ids: list[int]
    index: dict[int, int]
    coords: Mat
    members: list[MemberProps]
    restrained: NDArray[np.bool_]
    auto_restrained: list[str]
    warnings: list[str]
    k_global: sp.csr_matrix


def _release_dofs(m: Member) -> list[int]:
    if m.element == "truss":
        return [4, 5, 9, 10, 11]
    out = []
    for base, rel in ((0, m.release_i), (6, m.release_j)):
        if rel.torsion:
            out.append(base + 3)
        if rel.my:
            out.append(base + 4)
        if rel.mz:
            out.append(base + 5)
    if 3 in out and 9 in out:
        out.remove(3)  # torsion released at both ends would be a mechanism
    return sorted(out)


def build(model: ModelData, stiffness_factor: float = 1.0) -> StructureModel:
    """Members, properties, global stiffness and supports.

    ``stiffness_factor`` scales E and G of every member (0.8 for the reduced
    stiffness of the AISC Direct Analysis Method, Section C2.3)."""
    if not model.nodes or not model.members:
        raise AnalysisError("The model has no nodes or members")
    node_ids = [n.id for n in model.nodes]
    index = {nid: k for k, nid in enumerate(node_ids)}
    coords = np.array([[n.x, n.y, n.z] for n in model.nodes], dtype=float)
    sections = {s.id: s for s in model.sections}
    custom = {m.id: m for m in model.materials}
    errors: list[str] = []
    warnings: list[str] = []
    members: list[MemberProps] = []
    for m in model.members:
        if m.section is None or m.section not in sections:
            errors.append(f"Member {m.id} has no section")
            continue
        mat = custom.get(m.material or "") or material_by_id(m.material or "")
        if mat is None:
            errors.append(f"Member {m.id} has no material")
            continue
        try:
            sp = resolve(sections[m.section])
        except SectionNotFound as exc:
            errors.append(f"Member {m.id}: {exc}")
            continue
        if sp.Ixy and abs(sp.Ixy) > 1e-6 * max(sp.Ix, sp.Iy):
            warnings.append(
                f"Member {m.id} ({sp.designation}): unsymmetric section analysed about its "
                "geometric axes; the product of inertia is ignored"
            )
        pi, pj = coords[index[m.node_i]], coords[index[m.node_j]]
        r = local_axes(pi, pj, m.beta)
        length = float(np.linalg.norm(pj - pi))
        e, g = mat.E * stiffness_factor, mat.G * stiffness_factor
        k = local_stiffness(e, g, sp.A, sp.Ix, sp.Iy, sp.J, length)
        released = _release_dofs(m)
        kc, _ = condense(k, np.zeros(12), released)
        members.append(
            MemberProps(
                id=m.id,
                i=index[m.node_i],
                j=index[m.node_j],
                length=length,
                r=r,
                t=transformation(r),
                e=e,
                g=g,
                a=sp.A,
                iy=sp.Ix,
                iz=sp.Iy,
                j_tor=sp.J,
                w_self=sp.A * mat.density * G_ACC * 1e-6,
                released=released,
                k_local=kc,
            )
        )
    if errors:
        raise AnalysisError("; ".join(errors))
    n = len(node_ids) * 6
    kg = assemble(members, [mp.k_local for mp in members], n)
    if not any(s.node in index for s in model.supports):
        raise AnalysisError("The model has no supports")
    restrained = np.zeros(n, dtype=bool)
    for s in model.supports:
        if s.node not in index:
            continue
        base = index[s.node] * 6
        for dof, flag in enumerate((s.ux, s.uy, s.uz, s.rx, s.ry, s.rz)):
            restrained[base + dof] |= flag
    if model.plane == "XZ":
        for ni in range(len(node_ids)):
            for d in (1, 3, 5):  # uy, rx, rz: out of the XZ plane
                restrained[6 * ni + d] = True
    auto: list[str] = []
    diag = kg.diagonal()
    scale = float(np.max(np.abs(diag)))
    for d in range(n):
        if not restrained[d] and abs(diag[d]) <= 1e-12 * scale:
            restrained[d] = True
            auto.append(f"node {node_ids[d // 6]} {DOF_NAMES[d % 6]}")
    return StructureModel(model, node_ids, index, coords, members, restrained, auto, warnings, kg)


def assemble(members: list[MemberProps], k_locals: list[Mat], n: int) -> sp.csr_matrix:
    """Sparse global stiffness from local (condensed) member matrices."""
    rows, cols, vals = [], [], []
    for mp, kl in zip(members, k_locals, strict=True):
        ke = mp.t.T @ kl @ mp.t
        d = np.array(_dofs(mp))
        rows.append(np.repeat(d, 12))
        cols.append(np.tile(d, 12))
        vals.append(ke.ravel())
    k = sp.coo_matrix(
        (np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n)
    )
    return k.tocsr()


def _dofs(mp: MemberProps) -> list[int]:
    return [*range(6 * mp.i, 6 * mp.i + 6), *range(6 * mp.j, 6 * mp.j + 6)]


def member_loading(ml: MemberLoad, mp: MemberProps) -> MemberLoading:
    """Local loading of a member from a model member load."""
    L = mp.length
    if ml.direction.startswith("G"):
        e = np.zeros(3)
        e["XYZ".index(ml.direction[1])] = 1.0
        local = mp.r @ e
        factor = 1.0
        if ml.projected:
            factor = math.sqrt(max(0.0, 1.0 - float(mp.r[0] @ e) ** 2))
    else:
        local = np.zeros(3)
        local["XYZ".index(ml.direction[1])] = 1.0
        factor = 1.0
    if ml.kind == "point":
        return MemberLoading(points=[PointLoad(ml.x * L, local * ml.p)])
    w2 = ml.w1 if ml.w2 is None else ml.w2
    return MemberLoading(
        distributed=[
            DistributedLoad(ml.x1 * L, ml.x2 * L, local * ml.w1 * factor, local * w2 * factor)
        ]
    )


def self_weight_loading(mp: MemberProps) -> MemberLoading:
    q = mp.r @ np.array([0.0, 0.0, -mp.w_self])
    return MemberLoading(distributed=[DistributedLoad(0.0, mp.length, q, q)])


@dataclass
class CaseLoading:
    nodal: Vec  # global, 6 per node
    members: dict[int, MemberLoading]  # by member index


def case_loading(sm: StructureModel, case: LoadCase) -> CaseLoading:
    nodal = np.zeros(len(sm.node_ids) * 6)
    for nl in case.nodal_loads:
        if nl.node not in sm.index:
            raise AnalysisError(f"Load case {case.id}: node {nl.node} does not exist")
        base = sm.index[nl.node] * 6
        nodal[base : base + 6] += [nl.fx, nl.fy, nl.fz, nl.mx, nl.my, nl.mz]
    by_id = {mp.id: k for k, mp in enumerate(sm.members)}
    loads: dict[int, MemberLoading] = {}
    for ml in case.member_loads:
        if ml.member not in by_id:
            raise AnalysisError(f"Load case {case.id}: member {ml.member} does not exist")
        k = by_id[ml.member]
        loads.setdefault(k, MemberLoading()).extend(member_loading(ml, sm.members[k]))
    if case.self_weight:
        for k, mp in enumerate(sm.members):
            loads.setdefault(k, MemberLoading()).extend(self_weight_loading(mp))
    return CaseLoading(nodal, loads)


def set_stations(
    sm: StructureModel,
    loadings: Sequence[CaseLoading],
    extra: dict[int, list[float]] | None = None,
) -> None:
    """Result stations: equally spaced, plus both sides of point loads and
    the ends of partial distributed loads (the same for every case, so that
    combinations superpose). ``extra``: more stations per member id (mm)."""
    for k, mp in enumerate(sm.members):
        xs = {round(mp.length * s / (STATIONS - 1), 6) for s in range(STATIONS)}
        xs.update(round(x, 6) for x in (extra or {}).get(mp.id, []) if 0 <= x <= mp.length)
        points: set[float] = set()
        for cl in loadings:
            ml = cl.members.get(k)
            if ml is None:
                continue
            for d in ml.distributed:
                xs.update((round(d.x1, 6), round(d.x2, 6)))
            for p in ml.points:
                points.add(round(p.x, 6))
        st: list[tuple[float, bool]] = []
        for x in sorted(xs | points):
            if x in points and 0 < x < mp.length:
                st.append((x, False))
            st.append((x, True))
        mp.stations = st


@dataclass
class LinearResult:
    """Result vectors of one load case or combination (linear)."""

    u: Vec  # global displacements, 6 per node
    reactions: Vec  # global, 6 per node (zero at free DOFs)
    end_forces: list[Vec]  # per member, local, 12 (forces on the member)
    stations: list[Mat]  # per member, (n_stations, 6): N, Vy, Vz, T, My, Mz
    deflection: list[Mat]  # per member, (n_stations, 3): local u, v, w
    applied: Vec  # total applied global load (Fx, Fy, Fz, Mx, My, Mz about origin)

    def scaled(self, f: float) -> LinearResult:
        return LinearResult(
            self.u * f,
            self.reactions * f,
            [e * f for e in self.end_forces],
            [s * f for s in self.stations],
            [d * f for d in self.deflection],
            self.applied * f,
        )

    def add(self, o: LinearResult) -> LinearResult:
        return LinearResult(
            self.u + o.u,
            self.reactions + o.reactions,
            [a + b for a, b in zip(self.end_forces, o.end_forces, strict=True)],
            [a + b for a, b in zip(self.stations, o.stations, strict=True)],
            [a + b for a, b in zip(self.deflection, o.deflection, strict=True)],
            self.applied + o.applied,
        )


class Solver:
    """Checks the free-DOF stiffness for stability and solves load cases."""

    def __init__(self, sm: StructureModel, k_global: sp.csr_matrix | None = None) -> None:
        self.sm = sm
        self.k = sm.k_global if k_global is None else k_global
        self.free = np.flatnonzero(~sm.restrained)
        kff = self.k[self.free][:, self.free].tocsc()
        # Sparse LU without pivoting on the diagonal of a symmetric matrix: the
        # pivots are those of L D L^T, so all positive <=> positive definite.
        try:
            self.lu = splu(
                kff,
                permc_spec="MMD_AT_PLUS_A",
                diag_pivot_thresh=0.0,
                options={"SymmetricMode": True},
            )
            pivots = self.lu.U.diagonal()
        except RuntimeError:  # exactly singular
            pivots = np.zeros(1)
        kdiag = kff.diagonal()
        if len(pivots) and (np.min(pivots) <= 1e-12 * float(np.max(kdiag))):
            raise AnalysisError(_mechanism_message(sm, kff.toarray(), self.free))
        # Ill-conditioning check: a nearly singular matrix gives meaningless results
        ratio = float(np.max(kdiag) / np.min(pivots)) if len(pivots) else 1.0
        if ratio > 1e14:
            raise AnalysisError(
                "The structure is unstable or nearly so (stiffness matrix ill-conditioned); "
                "check supports, releases and bracing"
            )

    def load_vector(self, cl: CaseLoading) -> tuple[Vec, dict[int, Vec]]:
        sm = self.sm
        f = cl.nodal.copy()
        p_local: dict[int, Vec] = {}
        for k, ml in cl.members.items():
            mp = sm.members[k]
            _, pc = condense(_full_k(mp), equivalent_loads(ml, mp.length), mp.released)
            p_local[k] = pc
            f[_dofs(mp)] += mp.t.T @ pc
        return f, p_local

    def displacements(self, loads: list[Vec]) -> list[Vec]:
        if not loads:
            return []
        rhs = np.column_stack([f[self.free] for f in loads])
        sol = self.lu.solve(rhs)
        out = []
        for c in range(len(loads)):
            u = np.zeros(len(loads[0]))
            u[self.free] = sol[:, c]
            out.append(u)
        return out

    def solve_all(self, loadings: list[CaseLoading]) -> list[LinearResult]:
        vectors = [self.load_vector(cl) for cl in loadings]
        us = self.displacements([f for f, _ in vectors])
        return [
            self.result(cl, u, f, p_local)
            for cl, u, (f, p_local) in zip(loadings, us, vectors, strict=True)
        ]

    def solve(self, cl: CaseLoading) -> LinearResult:
        return self.solve_all([cl])[0]

    def result(
        self,
        cl: CaseLoading,
        u: Vec,
        f: Vec,
        p_local: dict[int, Vec],
        k_locals: list[Mat] | None = None,
        *,
        details: bool = True,
    ) -> LinearResult:
        """``details=False`` skips the station forces and deflections."""
        sm = self.sm
        reactions = self.k @ u - f
        reactions[~sm.restrained] = 0.0
        end_forces: list[Vec] = []
        stations: list[Mat] = []
        deflections: list[Mat] = []
        for k, mp in enumerate(sm.members):
            ul = mp.t @ u[_dofs(mp)]
            kl = mp.k_local if k_locals is None else k_locals[k]
            fe = kl @ ul - p_local.get(k, np.zeros(12))
            end_forces.append(fe)
            if details:
                loading = cl.members.get(k, MemberLoading())
                stations.append(internal_forces(mp, fe, loading))
                deflections.append(local_deflection(mp, ul, fe, loading))
        return LinearResult(u, reactions, end_forces, stations, deflections, _applied(sm, cl))


def _full_k(mp: MemberProps) -> Mat:
    return local_stiffness(mp.e, mp.g, mp.a, mp.iy, mp.iz, mp.j_tor, mp.length)


def _mechanism_message(sm: StructureModel, kff: Mat, free: NDArray[np.intp]) -> str:
    vals, vecs = np.linalg.eigh(kff)
    tol = 1e-10 * float(np.max(np.abs(vals)))
    modes = [k for k, v in enumerate(vals) if v < tol][:3]
    parts = []
    for k in modes:
        v = np.abs(vecs[:, k])
        top = np.argsort(v)[::-1][:4]
        dofs = [
            f"node {sm.node_ids[free[t] // 6]} {DOF_NAMES[free[t] % 6]}"
            for t in top
            if v[t] > 0.2 * v[top[0]]
        ]
        parts.append(", ".join(dofs))
    where = "; ".join(parts) if parts else "unknown location"
    return f"The structure is unstable (mechanism). Free movement at: {where}"


def forces_at(
    mp: MemberProps, fe: Vec, loading: MemberLoading, xs: Vec, with_point: NDArray[np.bool_]
) -> Mat:
    """N, Vy, Vz, T, My, Mz at positions ``xs`` from the end-i forces and the
    loads between end i and each position (statics). ``with_point`` says
    whether a point load exactly at the position is included.

    Sign convention: N > 0 tension; Vy, Vz and T act on the cut face whose
    outward normal is +x (right-hand rule); My > 0 puts the -z fibres in
    tension (sagging of a beam with z up), Mz > 0 puts the -y fibres in
    tension. With this convention w'' = My / (E Iy) and v'' = Mz / (E Iz).
    """
    n = len(xs)
    force = np.tile(fe[0:3], (n, 1))
    moment = np.tile(fe[3:6], (n, 1))
    # moment of the end-i force about the cut: r = (-s, 0, 0)
    moment += _cross_x(-xs, force)
    gx, gw = _GAUSS3
    for d in loading.distributed:
        a = d.x1
        b = np.minimum(d.x2, xs)
        active = b > a
        if not active.any():
            continue
        half, mid = np.where(active, (b - a) / 2, 0.0), (b + a) / 2
        for t, w in zip(gx, gw, strict=True):
            x = mid + half * t
            f = (x - d.x1) / (d.x2 - d.x1)
            q = (d.q1 + np.outer(f, d.q2 - d.q1)) * (w * half)[:, None]
            force += q
            moment += _cross_x(x - xs, q)
    for p in loading.points:
        on = (p.x < xs) | (with_point & (p.x <= xs))
        q = np.outer(on.astype(float), p.p)
        force += q
        moment += _cross_x(p.x - xs, q)
    out = np.empty((n, 6))
    out[:, 0:3] = -force
    out[:, 3] = -moment[:, 0]
    out[:, 4] = moment[:, 1]
    out[:, 5] = moment[:, 2]
    return out


def _cross_x(dx: Vec, q: Mat) -> Mat:
    """(dx, 0, 0) x q for each row."""
    out = np.zeros_like(q)
    out[:, 1] = -dx * q[:, 2]
    out[:, 2] = dx * q[:, 1]
    return out


def internal_forces(mp: MemberProps, fe: Vec, loading: MemberLoading) -> Mat:
    xs = np.array([s for s, _ in mp.stations])
    wp = np.array([w for _, w in mp.stations])
    return forces_at(mp, fe, loading, xs, wp)


FINE = 201


def local_deflection(
    mp: MemberProps, ul: Vec, fe: Vec, loading: MemberLoading, at: Vec | None = None
) -> Mat:
    """Local displacements (u, v, w) at the stations: axial linear, transverse
    from double integration of the curvature M / EI (moment evaluated exactly
    on a fine grid) with the end translations as boundary conditions, which
    stays valid with end releases. Axial deformation from distributed axial
    load is neglected in the drawing."""
    xs = np.array([s for s, _ in mp.stations]) if at is None else at
    out = np.zeros((len(xs), 3))
    L = mp.length
    out[:, 0] = ul[0] + (ul[6] - ul[0]) * xs / L
    fine = np.linspace(0.0, L, FINE)
    mf = forces_at(mp, fe, loading, fine, np.ones(FINE, dtype=bool))
    dx = np.diff(fine)
    for col, mcol, ei, a0, a1 in (
        (1, 5, mp.e * mp.iz, ul[1], ul[7]),
        (2, 4, mp.e * mp.iy, ul[2], ul[8]),
    ):
        kappa = mf[:, mcol] / ei
        slope = np.concatenate([[0.0], np.cumsum((kappa[1:] + kappa[:-1]) / 2 * dx)])
        disp = np.concatenate([[0.0], np.cumsum((slope[1:] + slope[:-1]) / 2 * dx)])
        c1 = (a1 - a0 - disp[-1]) / L
        out[:, col] = np.interp(xs, fine, disp) + a0 + c1 * xs
    return out


def _applied(sm: StructureModel, cl: CaseLoading) -> Vec:
    """Resultant of all applied loads: forces and moments about the origin."""
    total = np.zeros(6)
    f = cl.nodal.reshape(-1, 6)
    total[:3] += f[:, :3].sum(axis=0)
    total[3:] += f[:, 3:].sum(axis=0) + np.cross(sm.coords, f[:, :3]).sum(axis=0)
    gx, gw = _GAUSS3
    for k, ml in cl.members.items():
        mp = sm.members[k]
        origin, ex = sm.coords[mp.i], mp.r[0]
        pos: list[Mat] = []
        frc: list[Mat] = []
        for d in ml.distributed:
            half, mid = (d.x2 - d.x1) / 2, (d.x2 + d.x1) / 2
            x = mid + half * gx
            fr = (x - d.x1) / (d.x2 - d.x1)
            q = (d.q1 + np.outer(fr, d.q2 - d.q1)) * (gw * half)[:, None]
            pos.append(origin + np.outer(x, ex))
            frc.append(q @ mp.r)  # local -> global (rows)
        for p in ml.points:
            pos.append((origin + ex * p.x)[None, :])
            frc.append((p.p @ mp.r)[None, :])
        if pos:
            r_all, f_all = np.vstack(pos), np.vstack(frc)
            total[:3] += f_all.sum(axis=0)
            total[3:] += np.cross(r_all, f_all).sum(axis=0)
    return total


def reaction_resultant(sm: StructureModel, res: LinearResult) -> Vec:
    total = np.zeros(6)
    for k in range(len(sm.node_ids)):
        r = res.reactions[6 * k : 6 * k + 6]
        total[:3] += r[:3]
        total[3:] += r[3:] + np.cross(sm.coords[k], r[:3])
    return total


def node_list(nodes: Sequence[Node]) -> list[int]:
    return [n.id for n in nodes]
