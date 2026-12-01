"""Seismic weight lumping from self-weight and dead load cases."""

import pytest

from steel_engine.io.schema import ModelData
from steel_engine.loads.gravity import area_load_case
from steel_engine.loads.service import (
    LoadServiceError,
    node_heights,
    seismic_weight_nodes,
    self_weight_nodes,
    vertical_nodes,
)
from steel_engine.model.elements import BuiltUpISection
from steel_engine.model.loads import LoadCase, LoadType, MemberLoad
from steel_engine.model.templates import FrameBuildingParams, frame_building

SEC = BuiltUpISection(id="S1", d=400, bf_top=200, tf_top=10, bf_bot=200, tf_bot=10, tw=6)


def portal() -> ModelData:
    g = frame_building(
        FrameBuildingParams(
            width=20000,
            eave_height=6000,
            ridge_height=7000,
            single_frame=True,
            material="A992",
            column_section="S1",
            rafter_section="S1",
        )
    )
    return ModelData(
        plane=g.plane, nodes=g.nodes, members=g.members, supports=g.supports, sections=[SEC]
    )


def test_self_weight_total():
    m = portal()
    area = 2 * 200 * 10 + 380 * 6  # mm^2
    length = 2 * 6000 + 2 * (10000**2 + 1000**2) ** 0.5
    density = 490 * 0.45359237 / 0.3048**3
    expected = area * 1e-6 * length * 1e-3 * density * 9.80665
    assert sum(self_weight_nodes(m).values()) == pytest.approx(expected)


def test_dead_case_lumping_and_trapezoid():
    m = portal()
    case = area_load_case(
        "D", LoadType.DEAD, 0.2, m.nodes, m.members, projected=True, single_width=6000
    )
    total = sum(vertical_nodes(m, case).values())
    assert total == pytest.approx(0.2e-3 * 6000 * 20000)  # projected: horizontal area
    rafter = next(x for x in m.members if x.role.value == "rafter")
    tri = LoadCase(
        id="T", type=LoadType.DEAD, member_loads=[MemberLoad(member=rafter.id, w1=0.0, w2=-3.0)]
    )
    lumped = vertical_nodes(m, tri)
    # triangular load: one third to node i, two thirds to node j
    assert lumped[rafter.node_j] == pytest.approx(2 * lumped[rafter.node_i])


def test_seismic_weight_and_heights():
    m = portal()
    case = area_load_case(
        "D", LoadType.DEAD, 0.2, m.nodes, m.members, projected=False, single_width=6000
    )
    m = m.model_copy(update={"load_cases": [case]})
    w = seismic_weight_nodes(m, ["D"], include_self_weight=True)
    assert sum(w.values()) > sum(self_weight_nodes(m).values())
    h = node_heights(m)
    assert min(h.values()) == 0 and max(h.values()) == 7000
    with pytest.raises(LoadServiceError, match="Unknown"):
        seismic_weight_nodes(m, ["X"], include_self_weight=False)
    bare = m.model_copy(update={"sections": []})
    with pytest.raises(LoadServiceError):
        self_weight_nodes(bare)
