"""First-order linear analysis against closed-form results."""

import math

import numpy as np
import pytest

from steel_engine.analysis.elements import local_axes
from steel_engine.analysis.linear import AnalysisError
from steel_engine.analysis.run import run_linear
from steel_engine.io.schema import ModelData
from steel_engine.materials import material_by_id
from steel_engine.model.elements import BuiltUpISection
from steel_engine.sections.built_up import built_up_i_properties

SEC = BuiltUpISection(id="S1", d=400, bf_top=200, tf_top=12, bf_bot=200, tf_bot=12, tw=8)
P = built_up_i_properties(SEC)
E = material_by_id("A992").E
G = material_by_id("A992").G
EI = E * P.Ix  # major axis
EIy = E * P.Iy  # minor axis


def model(nodes, members, supports, cases, plane="3D", combinations=()):
    return ModelData.model_validate(
        {
            "plane": plane,
            "sections": [SEC.model_dump()],
            "nodes": [{"id": i, "x": x, "y": y, "z": z} for i, (x, y, z) in nodes.items()],
            "members": [
                {"id": k, "node_i": a, "node_j": b, "section": "S1", "material": "A992", **extra}
                for k, (a, b, extra) in members.items()
            ],
            "supports": supports,
            "load_cases": cases,
            "combinations": list(combinations),
        }
    )


FIXED = {"ux": True, "uy": True, "uz": True, "rx": True, "ry": True, "rz": True}


def at(res, mid, x):
    """Member forces row at station x (first matching station)."""
    stations = next(m for m in res.members if m.member == mid).stations
    k = min(range(len(stations)), key=lambda n: abs(stations[n] - x))
    return k


def forces(rs, mid):
    return np.array(next(m for m in rs.members if m.member == mid).forces)


def disp(rs, nid):
    return np.array(next(d for d in rs.displacements if d[0] == nid)[1:])


def test_local_axes_conventions():
    r = local_axes(np.zeros(3), np.array([1000.0, 0, 0]))
    assert np.allclose(r, [[1, 0, 0], [0, 1, 0], [0, 0, 1]])
    col = local_axes(np.zeros(3), np.array([0, 0, 1000.0]))
    assert np.allclose(col, [[0, 0, 1], [0, 1, 0], [-1, 0, 0]])
    rolled = local_axes(np.zeros(3), np.array([1000.0, 0, 0]), 90)
    assert np.allclose(rolled, [[1, 0, 0], [0, 0, 1], [0, -1, 0]])
    slope = local_axes(np.zeros(3), np.array([1000.0, 0, 1000.0]))
    assert slope[2][2] > 0 and np.allclose(slope[1], [0, 1, 0])


def test_cantilever_tip_load_and_torque():
    L, F, T = 4000.0, 10e3, 2e6
    m = model(
        {1: (0, 0, 0), 2: (L, 0, 0)},
        {1: (1, 2, {})},
        [{"node": 1, **FIXED}],
        [
            {"id": "P", "type": "D", "nodal_loads": [{"node": 2, "fz": -F}]},
            {"id": "T", "type": "D", "nodal_loads": [{"node": 2, "mx": T}]},
            {"id": "H", "type": "D", "nodal_loads": [{"node": 2, "fy": F}]},
        ],
    )
    res = run_linear(m)
    p, t, h = res.cases
    assert disp(p, 2)[2] == pytest.approx(-F * L**3 / (3 * EI), rel=1e-5)
    assert disp(p, 2)[4] == pytest.approx(F * L**2 / (2 * EI), rel=1e-5)  # ry = -dw/dx
    f = forces(p, 1)
    assert f[0][4] == pytest.approx(-F * L, rel=1e-5)  # hogging at the root
    assert f[0][2] == pytest.approx(-F, rel=1e-5)  # Vz on the +x face
    assert f[-1][4] == pytest.approx(0, abs=1e-6)
    assert disp(t, 2)[3] == pytest.approx(T * L / (G * P.J), rel=1e-5)
    assert forces(t, 1)[3][3] == pytest.approx(T, rel=1e-5)
    assert disp(h, 2)[1] == pytest.approx(F * L**3 / (3 * EIy), rel=1e-5)
    # tip deflection along the member from the curvature integration
    defl = np.array(next(x for x in p.members if x.member == 1).deflection)
    assert defl[-1][2] == pytest.approx(disp(p, 2)[2], rel=1e-5)
    mid = at(res, 1, L / 2)
    assert defl[mid][2] == pytest.approx(-F * (L / 2) ** 2 * (3 * L - L / 2) / (6 * EI), rel=1e-4)
    assert all(rs.equilibrium.ok for rs in res.cases)


def _beam(supports, load, n=1, plane="XZ", L=6000.0):
    nodes = {k + 1: (L * k / n, 0, 0) for k in range(n + 1)}
    members = {k + 1: (k + 1, k + 2, {}) for k in range(n)}
    return model(nodes, members, supports(n), [load], plane=plane), L


def test_simply_supported_udl():
    w = -5.0  # N/mm, downward
    m, L = _beam(
        lambda n: [
            {"node": 1, "ux": True, "uz": True},
            {"node": n + 1, "ux": False, "uz": True},
        ],
        {"id": "D", "type": "D", "member_loads": [{"member": 1, "direction": "GZ", "w1": w}]},
    )
    res = run_linear(m)
    rs = res.cases[0]
    k = at(res, 1, L / 2)
    assert forces(rs, 1)[k][4] == pytest.approx(-w * L**2 / 8, rel=1e-5)  # sagging > 0
    assert forces(rs, 1)[0][2] == pytest.approx(w * L / 2, rel=1e-5)
    defl = np.array(rs.members[0].deflection)
    assert defl[k][2] == pytest.approx(5 * w * L**4 / (384 * EI), rel=1e-4)
    reac = {int(r[0]): r for r in rs.reactions}
    assert reac[1][3] == pytest.approx(-w * L / 2) and reac[2][3] == pytest.approx(-w * L / 2)


def test_fixed_fixed_udl_and_point_load():
    w, F = -5.0, -20e3
    L = 6000.0
    m = model(
        {1: (0, 0, 0), 2: (L, 0, 0)},
        {1: (1, 2, {})},
        [{"node": 1, **FIXED}, {"node": 2, **FIXED}],
        [
            {"id": "U", "type": "D", "member_loads": [{"member": 1, "direction": "GZ", "w1": w}]},
            {
                "id": "P",
                "type": "D",
                "member_loads": [
                    {"member": 1, "kind": "point", "direction": "GZ", "p": F, "x": 0.25}
                ],
            },
        ],
    )
    res = run_linear(m)
    u, p = res.cases
    fu = forces(u, 1)
    assert fu[0][4] == pytest.approx(w * L**2 / 12, rel=1e-5)  # hogging
    assert fu[at(res, 1, L / 2)][4] == pytest.approx(-w * L**2 / 24, rel=1e-5)
    a, b = L / 4, 3 * L / 4
    fp = forces(p, 1)
    assert fp[0][4] == pytest.approx(F * a * b**2 / L**2, rel=1e-5)
    assert fp[-1][4] == pytest.approx(F * a**2 * b / L**2, rel=1e-5)
    stations = res.members[0].stations
    k = stations.index(a)
    assert stations[k + 1] == a  # both sides of the point load
    jump = fp[k + 1][2] - fp[k][2]
    assert jump == pytest.approx(-F, rel=1e-5)


def test_trapezoidal_partial_load_equilibrium_and_projection():
    L = 6000.0
    m = model(
        {1: (0, 0, 0), 2: (L, 0, L / 4)},
        {1: (1, 2, {})},
        [{"node": 1, **FIXED}, {"node": 2, "ux": True, "uy": True, "uz": True, "rx": True}],
        [
            {
                "id": "T",
                "type": "D",
                "member_loads": [
                    {"member": 1, "direction": "GZ", "w1": -2.0, "w2": -6.0, "x1": 0.2, "x2": 0.7},
                ],
            },
            {
                "id": "R",
                "type": "Lr",
                "member_loads": [{"member": 1, "direction": "GZ", "projected": True, "w1": -1.0}],
            },
        ],
    )
    res = run_linear(m)
    t, r = res.cases
    length = math.hypot(L, L / 4)
    expected = -(2.0 + 6.0) / 2 * 0.5 * length
    assert t.equilibrium.applied[2] == pytest.approx(expected, rel=1e-5)
    assert t.equilibrium.ok and r.equilibrium.ok
    # projected load: total equals w times the horizontal projection
    assert r.equilibrium.applied[2] == pytest.approx(-1.0 * L, rel=1e-5)


def test_portal_frame_pinned_bases_lateral_load():
    h, span, H = 6000.0, 12000.0, 50e3
    pin = {"ux": True, "uy": True, "uz": True, "rx": True, "rz": True}
    m = model(
        {1: (0, 0, 0), 2: (0, 0, h), 3: (span, 0, h), 4: (span, 0, 0)},
        {
            1: (1, 2, {"role": "column"}),
            2: (2, 3, {"role": "rafter"}),
            3: (4, 3, {"role": "column"}),
        },
        [{"node": 1, **pin}, {"node": 4, **pin}],
        [{"id": "W", "type": "W", "nodal_loads": [{"node": 2, "fx": H}]}],
        plane="XZ",
    )
    res = run_linear(m)
    reac = {int(r[0]): r[1:] for r in res.cases[0].reactions}
    # antisymmetric load on a symmetric frame: equal base shears
    # (exact only for an axially rigid rafter; rafter shortening shifts ~0.06 %)
    assert reac[1][0] == pytest.approx(-H / 2, rel=2e-3)
    assert reac[4][0] == pytest.approx(-H / 2, rel=2e-3)
    assert reac[1][0] + reac[4][0] == pytest.approx(-H, rel=1e-5)
    assert reac[1][2] == pytest.approx(-H * h / span, rel=1e-5)
    assert reac[4][2] == pytest.approx(H * h / span, rel=1e-5)
    # knee moment = base shear x height
    knee = forces(res.cases[0], 1)[-1][4]
    assert abs(knee) == pytest.approx(abs(reac[1][0]) * h, rel=1e-5)


def test_truss_and_releases():
    # Triangle truss: span 8 m, height 3 m, load 30 kN at the apex
    m = model(
        {1: (0, 0, 0), 2: (8000, 0, 0), 3: (4000, 0, 3000)},
        {
            1: (1, 3, {"element": "truss"}),
            2: (3, 2, {"element": "truss"}),
            3: (1, 2, {"element": "truss"}),
        },
        [{"node": 1, "ux": True, "uz": True}, {"node": 2, "uz": True, "ux": False}],
        [{"id": "P", "type": "D", "nodal_loads": [{"node": 3, "fz": -30e3}]}],
        plane="XZ",
    )
    res = run_linear(m)
    rs = res.cases[0]
    diag = math.hypot(4000, 3000)
    assert forces(rs, 1)[0][0] == pytest.approx(-15e3 * diag / 3000, rel=1e-5)
    assert forces(rs, 3)[0][0] == pytest.approx(15e3 * 4000 / 3000, rel=1e-5)
    assert np.allclose(forces(rs, 1)[:, 4], 0, atol=1e-6)
    assert res.auto_restrained  # rotations at truss-only joints
    # Propped cantilever: fixed at i, moment released at j on a pin
    L, w = 6000.0, -4.0
    m2 = model(
        {1: (0, 0, 0), 2: (L, 0, 0)},
        {1: (1, 2, {"release_j": {"my": True}})},
        [{"node": 1, **FIXED}, {"node": 2, "ux": False, "uz": True}],
        [{"id": "D", "type": "D", "member_loads": [{"member": 1, "direction": "GZ", "w1": w}]}],
        plane="XZ",
    )
    f = forces(run_linear(m2).cases[0], 1)
    assert f[0][4] == pytest.approx(w * L**2 / 8, rel=1e-5)
    assert f[-1][4] == pytest.approx(0, abs=1e-6)


def test_self_weight_and_combinations():
    L = 5000.0
    m = model(
        {1: (0, 0, 0), 2: (L, 0, 0)},
        {1: (1, 2, {})},
        [{"node": 1, **FIXED}],
        [
            {"id": "D", "type": "D", "self_weight": True},
            {"id": "L", "type": "L", "nodal_loads": [{"node": 2, "fz": -1e3}]},
        ],
        combinations=[
            {"id": "L1", "method": "LRFD", "factors": {"D": 1.2, "L": 1.6}},
        ],
    )
    res = run_linear(m)
    d, live = res.cases
    density = material_by_id("A992").density
    weight = P.A * 1e-6 * L * 1e-3 * density * 9.80665
    assert d.equilibrium.applied[2] == pytest.approx(-weight, rel=1e-5)
    (c,) = res.combinations
    assert disp(c, 2)[2] == pytest.approx(1.2 * disp(d, 2)[2] + 1.6 * disp(live, 2)[2], rel=1e-5)
    assert c.method == "LRFD" and c.equilibrium.ok


def test_mechanism_and_missing_data_are_reported():
    L = 5000.0
    m = model(
        {1: (0, 0, 0), 2: (L, 0, 0)},
        {1: (1, 2, {})},
        [{"node": 1, "ux": True, "uy": True, "uz": True}],
        [{"id": "D", "type": "D", "nodal_loads": [{"node": 2, "fz": -1e3}]}],
    )
    with pytest.raises(AnalysisError, match="unstable"):
        run_linear(m)
    m2 = m.model_copy(update={"load_cases": []})
    with pytest.raises(AnalysisError, match="no load cases"):
        run_linear(m2)
