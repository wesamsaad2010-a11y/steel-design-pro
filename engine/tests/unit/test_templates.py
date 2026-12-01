import math

import pytest
from pydantic import ValidationError

from steel_engine.model.checks import check_model
from steel_engine.model.elements import MemberRole
from steel_engine.model.templates import (
    CanopyParams,
    FrameBuildingParams,
    TrussParams,
    canopy,
    frame_building,
    truss,
)


def errors(g, sections=frozenset(), materials=frozenset({"A992"})):
    return [
        i
        for i in check_model(g.nodes, g.members, g.supports, set(sections), set(materials))
        if i.severity == "error"
    ]


def test_symmetric_gable_single_frame():
    g = frame_building(
        FrameBuildingParams(
            width=20000, eave_height=6000, ridge_height=7000, single_frame=True, base="fixed"
        )
    )
    assert g.plane == "XZ"
    assert len(g.nodes) == 5 and len(g.members) == 4 and len(g.supports) == 2
    ridge = max(g.nodes, key=lambda n: n.z)
    assert (ridge.x, ridge.z) == (10000, 7000)
    assert g.summary["roof_slope_left_deg"] == pytest.approx(math.degrees(math.atan(0.1)))
    assert all(s.kind == "fixed" for s in g.supports)
    assert errors(g) == []


def test_asymmetric_gable_ridge_position():
    g = frame_building(
        FrameBuildingParams(
            width=30000, eave_height=8000, ridge_height=9500, ridge_x=10000, single_frame=True
        )
    )
    ridge = max(g.nodes, key=lambda n: n.z)
    assert ridge.x == 10000
    assert g.summary["roof_slope_left_deg"] > g.summary["roof_slope_right_deg"]


def test_mono_slope_and_flat():
    m = frame_building(
        FrameBuildingParams(
            roof="mono_slope", width=12000, eave_height=4000, ridge_height=5200, single_frame=True
        )
    )
    tops = sorted((n.x, n.z) for n in m.nodes if n.z > 0)
    assert tops == [(0, 4000), (12000, 5200)]
    f = frame_building(
        FrameBuildingParams(roof="flat", width=12000, eave_height=4000, single_frame=True)
    )
    assert {n.z for n in f.nodes if n.z > 0} == {4000}


def test_multi_span_gable_interior_column_height():
    g = frame_building(
        FrameBuildingParams(
            width=40000,
            spans=[20000, 20000],
            eave_height=6000,
            ridge_height=8000,
            single_frame=True,
        )
    )
    cols = [m for m in g.members if m.role is MemberRole.COLUMN]
    assert len(cols) == 3
    # interior column at the ridge reaches the ridge height
    by_id = {n.id: n for n in g.nodes}
    assert max(by_id[c.node_j].z for c in cols) == 8000
    assert errors(g) == []


def test_3d_building_counts_and_bracing():
    g = frame_building(
        FrameBuildingParams(
            width=24000,
            length=48000,
            bays=8,
            eave_height=7000,
            ridge_height=8200,
            bracing_bays=[1, 8],
        )
    )
    roles = {r: sum(1 for m in g.members if m.role is r) for r in MemberRole}
    assert g.plane == "3D"
    assert roles[MemberRole.COLUMN] == 18  # 9 frames x 2
    assert roles[MemberRole.RAFTER] == 18  # 9 frames x 2 segments
    assert roles[MemberRole.EAVE_STRUT] == 16  # 2 eaves x 8 bays
    assert roles[MemberRole.STRUT] == 8  # ridge line
    assert roles[MemberRole.BRACE] == 2 * (4 + 4)  # per braced bay: 2 walls x 2 + 2 roof segs x 2
    assert all(m.element == "truss" for m in g.members if m.role is MemberRole.BRACE)
    assert g.summary["frame_spacing_mm"] == 6000
    assert errors(g) == []


@pytest.mark.parametrize(
    "kwargs, msg",
    [
        ({"ridge_height": 5000}, "greater than the eave"),
        ({"spans": [10000, 5000]}, "add up"),
        ({"ridge_x": 25000}, "inside the building"),
        ({"single_frame": False, "length": 0}, "length is required"),
        ({"single_frame": False, "length": 30000, "bays": 5, "bracing_bays": [6]}, "out of range"),
    ],
)
def test_invalid_frame_params(kwargs, msg):
    base = {"width": 20000, "eave_height": 6000, "ridge_height": 7000, "single_frame": True}
    base.update(kwargs)
    with pytest.raises(ValidationError, match=msg):
        FrameBuildingParams(**base)


def test_canopy_t_shape():
    c = canopy(
        CanopyParams(
            column_height=3000,
            cantilever_left=2500,
            cantilever_right=2500,
            slope=0.05,
            length=25000,
            bays=5,
        )
    )
    assert len([m for m in c.members if m.role is MemberRole.COLUMN]) == 6
    tips = sorted({(n.x, n.z) for n in c.nodes if n.x != 0})
    assert tips == [(-2500, 2875), (2500, 3125)]
    assert errors(c) == []


@pytest.mark.parametrize("pattern, members", [("pratt", 33), ("howe", 33), ("warren", 31)])
def test_truss_patterns(pattern, members):
    t = truss(TrussParams(pattern=pattern, span=24000, depth=2000, panels=8))
    assert len(t.members) == members
    # statically determinate plane truss: m + r = 2j (r = 3 for pin + roller)
    joints = {n for m in t.members for n in (m.node_i, m.node_j)}
    assert len(t.members) + 3 == 2 * len(joints)
    assert all(m.element == "truss" for m in t.members)
    assert errors(t) == []


def test_pratt_needs_even_panels():
    with pytest.raises(ValidationError, match="even"):
        TrussParams(span=10000, depth=1000, panels=5)


def test_checks_catch_problems():
    from steel_engine.model.elements import Member, Node, Support

    nodes = [
        Node(id=1, x=0, y=0, z=0),
        Node(id=2, x=0, y=0, z=0.5),
        Node(id=3, x=5, y=0, z=0),
        Node(id=4, x=9000, y=0, z=0),
        Node(id=5, x=9000, y=0, z=3000),
    ]
    members = [
        Member(id=1, node_i=1, node_j=3, section="S1", material="A992"),
        Member(id=2, node_i=4, node_j=5, section="NOPE"),
        Member(id=3, node_i=1, node_j=99),
        Member(id=4, node_i=3, node_j=4),
    ]
    codes = {i.code for i in check_model(nodes, members, [Support(node=1)], {"S1"}, {"A992"})}
    assert {
        "coincident_nodes",
        "missing_section",
        "missing_node",
        "material_unassigned",
        "section_unassigned",
        "orphan_node",
    } <= codes
    floating = [Member(id=9, node_i=4, node_j=5, section="S1", material="A992")]
    assert "disconnected" in {
        i.code
        for i in check_model(nodes, floating + members[:1], [Support(node=1)], {"S1"}, {"A992"})
    }
    assert "no_supports" in {i.code for i in check_model(nodes, members, [], set(), set())}
