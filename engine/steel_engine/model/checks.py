"""Model consistency checks (geometry and references only).

These checks do not prove the structure is stable or adequate; stability is
assessed by the analysis engine (Phase 4).
"""

from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass
from typing import Literal

from steel_engine.model.elements import Member, Node, Support


@dataclass(frozen=True)
class ModelIssue:
    severity: Literal["error", "warning"]
    code: str
    message: str


COINCIDENT_TOL_MM = 1.0


def check_model(
    nodes: list[Node],
    members: list[Member],
    supports: list[Support],
    section_ids: set[str],
    material_ids: set[str],
) -> list[ModelIssue]:
    issues: list[ModelIssue] = []

    def err(code: str, message: str) -> None:
        issues.append(ModelIssue("error", code, message))

    def warn(code: str, message: str) -> None:
        issues.append(ModelIssue("warning", code, message))

    by_id: dict[int, Node] = {}
    for n in nodes:
        if n.id in by_id:
            err("duplicate_node", f"Node id {n.id} is used more than once")
        by_id[n.id] = n
    seen_members: set[int] = set()
    for m in members:
        if m.id in seen_members:
            err("duplicate_member", f"Member id {m.id} is used more than once")
        seen_members.add(m.id)

    # Coincident nodes (grid hashing at the tolerance).
    cells: dict[tuple[int, int, int], list[Node]] = defaultdict(list)
    for n in nodes:
        key = (
            math.floor(n.x / COINCIDENT_TOL_MM),
            math.floor(n.y / COINCIDENT_TOL_MM),
            math.floor(n.z / COINCIDENT_TOL_MM),
        )
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for other in cells.get((key[0] + dx, key[1] + dy, key[2] + dz), []):
                        if (
                            math.dist((n.x, n.y, n.z), (other.x, other.y, other.z))
                            < COINCIDENT_TOL_MM
                        ):
                            err(
                                "coincident_nodes",
                                f"Nodes {other.id} and {n.id} are closer than 1 mm",
                            )
        cells[key].append(n)

    connected: set[int] = set()
    for m in members:
        a, b = by_id.get(m.node_i), by_id.get(m.node_j)
        if a is None or b is None:
            err("missing_node", f"Member {m.id} references a node that does not exist")
            continue
        connected.update((a.id, b.id))
        if math.dist((a.x, a.y, a.z), (b.x, b.y, b.z)) < COINCIDENT_TOL_MM:
            err("zero_length", f"Member {m.id} is shorter than 1 mm")
        if m.section is None:
            warn("section_unassigned", f"Member {m.id} ({m.role.value}) has no section assigned")
        elif m.section not in section_ids:
            err("missing_section", f"Member {m.id} references unknown section {m.section!r}")
        if m.material is None:
            warn("material_unassigned", f"Member {m.id} has no material assigned")
        elif m.material not in material_ids:
            err("missing_material", f"Member {m.id} references unknown material {m.material!r}")

    for node in nodes:
        if node.id not in connected:
            warn("orphan_node", f"Node {node.id} is not connected to any member")
    supported = {s.node for s in supports}
    for s in supports:
        if s.node not in by_id:
            err("missing_node", f"Support references node {s.node} that does not exist")
    if members and not supports:
        err("no_supports", "The model has no supports")

    # Connectivity: every member reachable from a supported node.
    adj: dict[int, set[int]] = defaultdict(set)
    for m in members:
        adj[m.node_i].add(m.node_j)
        adj[m.node_j].add(m.node_i)
    reached: set[int] = set()
    stack = [n for n in supported if n in by_id]
    while stack:
        nid = stack.pop()
        if nid in reached:
            continue
        reached.add(nid)
        stack.extend(adj[nid] - reached)
    floating = sorted(connected - reached)
    if supports and floating:
        err(
            "disconnected",
            f"{len(floating)} node(s) are not connected to any support, e.g. node {floating[0]}",
        )
    return issues
