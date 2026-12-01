"""Area loads to frame members and ASCE 7-22 roof live load reduction (4.8)."""

import pytest

from steel_engine.core.units import MM_PER_FOOT, psf_to_kpa
from steel_engine.loads.gravity import (
    LoadGenerationError,
    area_load_case,
    roof_live_case,
    roof_live_load,
    tributary_widths,
)
from steel_engine.model.loads import LoadType
from steel_engine.model.templates import FrameBuildingParams, TrussParams, frame_building, truss

FT2 = MM_PER_FOOT**2


def test_psf_conversion():
    assert psf_to_kpa(20) == pytest.approx(0.9576052, rel=1e-7)


@pytest.mark.parametrize(
    "at_ft2, f, r1, r2, lr",
    [
        (150, 1.0, 1.0, 1.0, 20.0),  # no reduction for small areas and flat slopes
        (400, 1.0, 0.8, 1.0, 16.0),  # R1 = 1.2 - 0.001 At
        (1000, 1.0, 0.6, 1.0, 12.0),  # R1 = 0.6, Lr = 12 psf minimum
        (150, 6.0, 1.0, 0.9, 18.0),  # R2 = 1.2 - 0.05 F
        (1000, 12.0, 0.6, 0.6, 12.0),  # 20 x 0.36 = 7.2 -> limited to 12 psf
    ],
)
def test_roof_live_reduction(at_ft2, f, r1, r2, lr):
    res = roof_live_load(at_ft2 * FT2, f / 12)
    assert res.r1 == pytest.approx(r1)
    assert res.r2 == pytest.approx(r2)
    assert res.lr_psf == pytest.approx(lr)


def _building():
    return frame_building(
        FrameBuildingParams(width=24000, length=36000, bays=6, eave_height=7000, ridge_height=8200)
    )


def test_tributary_widths_end_and_interior_frames():
    m = _building()
    w = tributary_widths(m.nodes, m.members)
    assert w[0.0] == 3000 and w[36000.0] == 3000
    assert w[12000.0] == 6000
    with pytest.raises(LoadGenerationError, match="tributary"):
        tributary_widths(m.nodes[:1], m.members)


def test_dead_load_on_rafters_totals_the_roof_area():
    m = _building()
    case = area_load_case("D", LoadType.DEAD, 0.15, m.nodes, m.members, projected=False)
    nodes = {n.id: n for n in m.nodes}
    total = 0.0
    for ld in case.member_loads:
        mem = next(x for x in m.members if x.id == ld.member)
        a, b = nodes[mem.node_i], nodes[mem.node_j]
        length = ((b.x - a.x) ** 2 + (b.z - a.z) ** 2) ** 0.5
        total += -ld.w1 * length
    sloped = 2 * (12000**2 + 1200**2) ** 0.5 * 36000  # sloped roof area, mm^2
    assert total == pytest.approx(0.15e-3 * sloped)
    assert all(not ld.projected and ld.direction == "GZ" for ld in case.member_loads)


def test_roof_live_on_building_is_projected_and_reduced():
    m = _building()
    case = roof_live_case("Lr", m.nodes, m.members, reduce=True)
    # At = 24 m x 3 m end frame = 72 m2 = 775 ft2 -> R1 = 0.6; slope 1.2/12 = 1.2 in/ft
    assert case.generated_by["Lr_psf"] == pytest.approx(12.0)
    assert all(ld.projected for ld in case.member_loads)
    assert case.status == "NOT_VALIDATED"
    assert "Eq. 4.8-1" in case.notes[0]


def test_truss_gets_nodal_loads_on_top_chord():
    t = truss(TrussParams(span=24000, depth=2000, panels=8))
    case = area_load_case(
        "D", LoadType.DEAD, 0.5, t.nodes, t.members, projected=False, single_width=6000
    )
    assert not case.member_loads
    total = sum(-ld.fz for ld in case.nodal_loads)
    assert total == pytest.approx(0.5e-3 * 6000 * 24000)
    assert len(case.nodal_loads) == 9
