"""ASCE 7-22 Chapter 28 low-rise MWFRS wind loads on frames."""

import math

import pytest

from steel_engine.core.units import MM_PER_FOOT, psf_to_kpa
from steel_engine.loads.wind import WindInputError, kz
from steel_engine.loads.wind_low_rise import (
    WindLowRiseInput,
    dimension_a,
    gcpf_case1,
    low_rise_wind_cases,
    minimum_wind_cases,
)
from steel_engine.model.templates import FrameBuildingParams, frame_building

V = 45.0  # m/s, an input in every test (never assumed by the engine)


def test_gcpf_case1_rows_and_interpolation():
    assert gcpf_case1(0)["2E"] == -1.07
    assert gcpf_case1(5) == gcpf_case1(0)
    assert gcpf_case1(20)["1"] == 0.53
    assert gcpf_case1(40)["2"] == 0.21
    assert gcpf_case1(12.5)["1"] == pytest.approx((0.40 + 0.53) / 2)
    assert gcpf_case1(25)["3"] == pytest.approx((-0.48 - 0.43) / 2)
    with pytest.raises(WindInputError):
        gcpf_case1(-1)


def test_dimension_a_limits():
    # 10% of least dimension governs
    assert dimension_a(12000, 6000, 5) == pytest.approx(1200)
    # 0.4 h governs
    assert dimension_a(40000, 6000, 5) == pytest.approx(2400)
    # not less than 3 ft
    assert dimension_a(6000, 2000, 5) == pytest.approx(3 * MM_PER_FOOT)
    # theta <= 7 deg and least dimension over 300 ft: limited to 0.8 h (4000),
    # below the 4% minimum of 4800
    assert dimension_a(120000, 5000, 2) == pytest.approx(4000)
    assert dimension_a(120000, 5000, 10) == pytest.approx(4800)


def building(**kw):
    p = {
        "width": 20000,
        "length": 12000,
        "bays": 2,
        "eave_height": 6000,
        "ridge_height": 7000,
    }
    p.update(kw)
    return frame_building(FrameBuildingParams(**p))


def _inp(**kw):
    args = {"v_mps": V, "exposure": "C", "enclosure": "enclosed"}
    args.update(kw)
    return WindLowRiseInput(**args)


def _by_member(case):
    out = {}
    for ld in case.member_loads:
        out.setdefault(ld.member, []).append(ld)
    return out


def test_interior_frame_case1_matches_hand_calculation():
    m = building()
    cases = low_rise_wind_cases(m.nodes, m.members, _inp())
    assert len(cases) == 16  # 2 load cases x 4 directions/corners x 2 GCpi signs
    c = cases[0]  # LC1 +X, corner at Y min, +GCpi
    assert c.generated_by["direction"] == "+X" and c.generated_by["GCpi"] == 0.18
    nodes = {n.id: n for n in m.nodes}
    theta = math.degrees(math.atan(1000 / 10000))
    h = 6000  # eave height, theta <= 10 deg
    qh = psf_to_kpa(0.00256 * kz(h, "C") * (V / 0.44704) ** 2)
    assert c.generated_by["qh_kPa"] == pytest.approx(qh)
    qkd = qh * 0.85 * 1e-3
    gc = gcpf_case1(theta)
    loads = _by_member(c)
    mid = next(
        mm
        for mm in m.members
        if mm.role.value == "column" and nodes[mm.node_i].y == 6000 and nodes[mm.node_i].x == 0
    )
    (wall,) = loads[mid.id]
    # Interior frame: strip 3 m to 9 m from the end, beyond 2a = 2.4 m.
    assert wall.direction == "GX"
    assert wall.w1 == pytest.approx(qkd * (gc["1"] - 0.18) * 6000)
    lee = next(
        mm
        for mm in m.members
        if mm.role.value == "column" and nodes[mm.node_i].y == 6000 and nodes[mm.node_i].x == 20000
    )
    (wall4,) = loads[lee.id]
    # Leeward suction pulls the wall outward, +X.
    assert wall4.w1 == pytest.approx(-qkd * (gc["4"] - 0.18) * 6000)
    assert wall4.w1 > 0
    rafter = next(
        mm
        for mm in m.members
        if mm.role.value == "rafter"
        and nodes[mm.node_i].y == 6000
        and min(nodes[mm.node_i].x, nodes[mm.node_j].x) == 0
    )
    rl = {ld.direction: ld for ld in loads[rafter.id]}
    s = (gc["2"] - 0.18) * 6000
    nx, nz = -1000 / math.hypot(1000, 10000), 10000 / math.hypot(1000, 10000)
    assert rl["GX"].w1 == pytest.approx(-qkd * s * nx)
    assert rl["GZ"].w1 == pytest.approx(-qkd * s * nz)
    assert rl["GZ"].w1 > 0  # uplift


def test_end_frame_includes_end_zone_strip():
    m = building()
    c = low_rise_wind_cases(m.nodes, m.members, _inp())[0]
    nodes = {n.id: n for n in m.nodes}
    gc = gcpf_case1(c.generated_by["theta_deg"])
    qkd = c.generated_by["qh_kPa"] * 0.85 * 1e-3
    a = c.generated_by["a_mm"]
    assert a == pytest.approx(1200)
    col = next(
        mm
        for mm in m.members
        if mm.role.value == "column" and nodes[mm.node_i].y == 0 and nodes[mm.node_i].x == 0
    )
    (wall,) = _by_member(c)[col.id]
    expected = qkd * ((gc["1E"] - 0.18) * 2 * a + (gc["1"] - 0.18) * (3000 - 2 * a))
    assert wall.w1 == pytest.approx(expected)
    # Corner at the far end: the same frame has no end zone.
    c_far = low_rise_wind_cases(m.nodes, m.members, _inp())[1]
    (wall_far,) = _by_member(c_far)[col.id]
    assert wall_far.w1 == pytest.approx(qkd * (gc["1"] - 0.18) * 3000)


def test_zone2_switches_to_zone3_beyond_2_5_he():
    # Low eave: 2.5 he = 7.5 m < half the width (10 m), so the windward rafter
    # carries zone 2 for 7.5 m and zone 3 beyond.
    m = building(eave_height=3000, ridge_height=4000)
    c = low_rise_wind_cases(m.nodes, m.members, _inp())[0]
    nodes = {n.id: n for n in m.nodes}
    rafter = next(
        mm
        for mm in m.members
        if mm.role.value == "rafter"
        and nodes[mm.node_i].y == 6000
        and min(nodes[mm.node_i].x, nodes[mm.node_j].x) == 0
    )
    gz = sorted(
        (ld for ld in _by_member(c)[rafter.id] if ld.direction == "GZ"), key=lambda ld: ld.x1
    )
    gc = gcpf_case1(c.generated_by["theta_deg"])
    assert len(gz) == 2
    a_n = nodes[rafter.node_i]
    f = 7500 / 10000 if a_n.x == 0 else 2500 / 10000
    assert {round(gz[0].x2, 6), round(gz[1].x1, 6)} == {round(f, 6)}
    ratio = gz[1].w1 / gz[0].w1
    z2, z3 = gc["2"] - 0.18, gc["3"] - 0.18
    assert ratio == pytest.approx(z3 / z2) or ratio == pytest.approx(z2 / z3)


def test_case2_side_walls_and_windward_end_strip():
    m = building()
    cases = low_rise_wind_cases(m.nodes, m.members, _inp())
    c = cases[4]  # LC2 +Y, corner on X min side, +GCpi
    assert c.generated_by["load_case"] == 2 and c.generated_by["direction"] == "+Y"
    nodes = {n.id: n for n in m.nodes}
    qkd = c.generated_by["qh_kPa"] * 0.85 * 1e-3
    a = c.generated_by["a_mm"]
    end = next(
        mm
        for mm in m.members
        if mm.role.value == "column" and nodes[mm.node_i].y == 0 and nodes[mm.node_i].x == 0
    )
    (w,) = _by_member(c)[end.id]
    expected = -qkd * ((-0.48 - 0.18) * 2 * a + (-0.45 - 0.18) * (3000 - 2 * a)) * -1
    assert w.w1 == pytest.approx(expected)
    assert w.w1 < 0  # suction pulls the X-min wall outward (-X)


def test_frames_load_balance_case1_horizontal():
    """Sum of horizontal loads of the interior frame equals the hand total."""
    m = building()
    c = low_rise_wind_cases(m.nodes, m.members, _inp())[0]
    nodes = {n.id: n for n in m.nodes}
    gc = gcpf_case1(c.generated_by["theta_deg"])
    qkd = c.generated_by["qh_kPa"] * 0.85 * 1e-3
    total = 0.0
    for ld in c.member_loads:
        mm = next(x for x in m.members if x.id == ld.member)
        a, b = nodes[mm.node_i], nodes[mm.node_j]
        if a.y != 6000 or ld.direction != "GX":
            continue
        length = math.dist((a.x, a.z), (b.x, b.z))
        total += ld.w1 * length * (ld.x2 - ld.x1)
    # walls 6 m high, roof rise 1 m per slope; GCpi cancels between opposite faces
    walls = (gc["1"] - gc["4"]) * 6000
    roof = (gc["2"] - gc["3"]) * 1000  # windward suction pulls -X, leeward +X
    assert total == pytest.approx(qkd * 6000 * (walls + roof))


def test_refusals():
    m = building()
    with pytest.raises(WindInputError, match="open buildings"):
        low_rise_wind_cases(m.nodes, m.members, _inp(enclosure="open"))
    tall = building(eave_height=19000, ridge_height=20000, length=60000, width=60000, bays=4)
    with pytest.raises(WindInputError, match="low-rise"):
        low_rise_wind_cases(tall.nodes, tall.members, _inp())
    narrow = building(length=4000, bays=1)
    with pytest.raises(WindInputError, match="low-rise"):
        low_rise_wind_cases(narrow.nodes, narrow.members, _inp())
    mono = frame_building(
        FrameBuildingParams(
            roof="mono_slope",
            width=12000,
            length=12000,
            bays=2,
            eave_height=5000,
            ridge_height=6000,
        )
    )
    with pytest.raises(WindInputError, match="Monoslope"):
        low_rise_wind_cases(mono.nodes, mono.members, _inp())


def test_single_frame_needs_length_and_uses_end_strip():
    m = frame_building(
        FrameBuildingParams(width=20000, eave_height=6000, ridge_height=7000, single_frame=True)
    )
    with pytest.raises(WindInputError, match="building length"):
        low_rise_wind_cases(m.nodes, m.members, _inp(single_width=6000))
    interior = low_rise_wind_cases(
        m.nodes, m.members, _inp(single_width=6000, building_length=36000)
    )[0]
    end = low_rise_wind_cases(
        m.nodes, m.members, _inp(single_width=6000, building_length=36000, end_frame=True)
    )[0]
    col = interior.member_loads[0].member
    wi = next(ld for ld in interior.member_loads if ld.member == col).w1
    we = next(ld for ld in end.member_loads if ld.member == col).w1
    assert we > wi  # end zone 1E is larger than zone 1


def test_minimum_load_section_28_3_6():
    m = building()
    nodes = {n.id: n for n in m.nodes}
    cases = minimum_wind_cases(m.nodes, m.members, _inp())
    assert [c.id for c in cases] == ["Wmin+X", "Wmin-X"]
    c = cases[0]
    total = 0.0
    for ld in c.member_loads:
        mm = next(x for x in m.members if x.id == ld.member)
        a, b = nodes[mm.node_i], nodes[mm.node_j]
        if a.y != 6000:
            continue
        # projected loads act per vertical projection; columns are vertical
        total += ld.w1 * abs(b.z - a.z)
    assert total == pytest.approx(
        psf_to_kpa(16) * 1e-3 * 6000 * 6000 + psf_to_kpa(8) * 1e-3 * 6000 * 1000
    )
    assert minimum_wind_cases(m.nodes, m.members, _inp(enclosure="partially_open")) == []
