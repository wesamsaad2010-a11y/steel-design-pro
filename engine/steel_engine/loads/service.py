"""Helpers that turn a model and its load cases into nodal quantities.

Used for the effective seismic weight W (ASCE 7-22 12.7.2) and for checks.
Member loads are lumped half to each end node, which is exact for the total
and sufficient for lumping mass at the nodes.
"""

from __future__ import annotations

import math

from steel_engine.io.schema import ModelData
from steel_engine.materials import material_by_id
from steel_engine.model.elements import Member, Node
from steel_engine.model.loads import LoadCase
from steel_engine.sections.resolve import SectionNotFound, resolve

G = 9.80665  # m/s^2, standard gravity (exact)


class LoadServiceError(ValueError):
    pass


def member_length(nodes: dict[int, Node], m: Member) -> float:
    a, b = nodes[m.node_i], nodes[m.node_j]
    return math.dist((a.x, a.y, a.z), (b.x, b.y, b.z))


def _horizontal_length(nodes: dict[int, Node], m: Member) -> float:
    a, b = nodes[m.node_i], nodes[m.node_j]
    return math.hypot(b.x - a.x, b.y - a.y)


def self_weight_nodes(model: ModelData) -> dict[int, float]:
    """Self-weight of all members (N) lumped at their end nodes."""
    nodes = {n.id: n for n in model.nodes}
    sections = {s.id: s for s in model.sections}
    custom = {m.id: m for m in model.materials}
    out: dict[int, float] = {}
    for m in model.members:
        if m.section is None or m.section not in sections:
            raise LoadServiceError(f"Member {m.id} has no section, so its self-weight is unknown")
        try:
            area = resolve(sections[m.section]).A  # mm^2
        except SectionNotFound as exc:
            raise LoadServiceError(str(exc)) from None
        mat = custom.get(m.material or "") or material_by_id(m.material or "")
        if mat is None:
            raise LoadServiceError(f"Member {m.id} has no material, so its density is unknown")
        weight = area * 1e-6 * member_length(nodes, m) * 1e-3 * mat.density * G  # N
        for n in (m.node_i, m.node_j):
            out[n] = out.get(n, 0.0) + weight / 2
    return out


def vertical_nodes(model: ModelData, case: LoadCase) -> dict[int, float]:
    """Downward load (N, positive down) of a case lumped at the nodes.

    Only global vertical (GZ) loads count; local or horizontal loads are
    refused because a dead load case should not contain them.
    """
    nodes = {n.id: n for n in model.nodes}
    members = {m.id: m for m in model.members}
    out: dict[int, float] = {}
    for nl in case.nodal_loads:
        if nl.fx or nl.fy:
            raise LoadServiceError(f"Load case {case.id} has horizontal nodal loads")
        out[nl.node] = out.get(nl.node, 0.0) - nl.fz
    for ml in case.member_loads:
        if ml.direction != "GZ":
            raise LoadServiceError(f"Load case {case.id} has non-vertical member loads")
        m = members[ml.member]
        if ml.kind == "point":
            total, frac = -ml.p, ml.x
        else:
            length = _horizontal_length(nodes, m) if ml.projected else member_length(nodes, m)
            w2 = ml.w1 if ml.w2 is None else ml.w2
            total = -(ml.w1 + w2) / 2 * (ml.x2 - ml.x1) * length
            # centroid of the trapezoid, as a fraction of the member length
            span = ml.x2 - ml.x1
            c = (ml.w1 + 2 * w2) / (3 * (ml.w1 + w2)) if (ml.w1 + w2) else 0.5
            frac = ml.x1 + c * span
        out[m.node_i] = out.get(m.node_i, 0.0) + total * (1 - frac)
        out[m.node_j] = out.get(m.node_j, 0.0) + total * frac
    return out


def seismic_weight_nodes(
    model: ModelData, dead_case_ids: list[str], include_self_weight: bool
) -> dict[int, float]:
    cases = {c.id: c for c in model.load_cases}
    out: dict[int, float] = self_weight_nodes(model) if include_self_weight else {}
    for cid in dead_case_ids:
        if cid not in cases:
            raise LoadServiceError(f"Unknown load case {cid}")
        for n, w in vertical_nodes(model, cases[cid]).items():
            out[n] = out.get(n, 0.0) + w
    return out


def node_heights(model: ModelData) -> dict[int, float]:
    zmin = min(n.z for n in model.nodes)
    return {n.id: n.z - zmin for n in model.nodes}
