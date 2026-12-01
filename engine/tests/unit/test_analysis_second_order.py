"""Second-order elastic analysis against closed-form beam-column solutions."""

import math

import pytest
from test_analysis_linear import EI, FIXED, model

from steel_engine.analysis.linear import AnalysisError
from steel_engine.analysis.second_order import run_second_order
from steel_engine.model.loads import Combination


def _combo(**factors):
    return Combination(id="C1", method="LRFD", factors=factors or {"A": 1.0})


def _column(p, h, L=6000.0):
    return model(
        {1: (0, 0, 0), 2: (0, 0, L)},
        {1: (1, 2, {})},
        [{"node": 1, **FIXED}],
        [{"id": "A", "type": "D", "nodal_loads": [{"node": 2, "fz": -p, "fx": h}]}],
        plane="XZ",
    ), L


def test_cantilever_column_p_delta_matches_exact_solution():
    L = 6000.0
    pcr = math.pi**2 * EI / (4 * L**2)
    p, h = 0.3 * pcr, 10e3
    m, L = _column(p, h, L)
    _, out = run_second_order(m, [_combo()])
    (_, res, iterations, amp) = out[0]
    k = math.sqrt(p / EI)
    exact = h / p * (math.tan(k * L) / k - L)
    u = res.u.reshape(-1, 6)
    assert u[1][0] == pytest.approx(exact, rel=2e-3)
    assert amp > 1.3  # a real amplification of the displacements
    # base moment includes P x delta
    base = res.stations[0][0][4]
    assert abs(base) == pytest.approx(h * L + p * exact, rel=2e-3)
    assert iterations >= 1


def test_beam_column_udl_midspan_moment_matches_exact_solution():
    L, w = 8000.0, -6.0
    pe = math.pi**2 * EI / L**2
    p = 0.4 * pe
    m = model(
        {1: (0, 0, 0), 2: (L, 0, 0)},
        {1: (1, 2, {})},
        [
            {"node": 1, "ux": True, "uz": True},
            {"node": 2, "ux": False, "uz": True},
        ],
        [
            {
                "id": "A",
                "type": "D",
                "member_loads": [{"member": 1, "direction": "GZ", "w1": w}],
                "nodal_loads": [{"node": 2, "fx": -p}],
            }
        ],
        plane="XZ",
    )
    _, out = run_second_order(m, [_combo()])
    res = out[0][1]
    k = math.sqrt(p / EI)
    exact = -w / k**2 * (1 / math.cos(k * L / 2) - 1)
    mid = len(res.stations[0]) // 2
    assert res.stations[0][mid][4] == pytest.approx(exact, rel=5e-3)
    assert res.stations[0][mid][4] > -w * L**2 / 8  # amplified above first order


def test_tension_stiffens_and_buckling_is_reported():
    L = 6000.0
    m, _ = _column(-200e3, 10e3, L)  # tension
    _, out = run_second_order(m, [_combo()])
    assert out[0][3] < 1.0
    pcr = math.pi**2 * EI / (4 * L**2)
    m2, _ = _column(1.2 * pcr, 10e3, L)
    with pytest.raises(AnalysisError, match="unstable"):
        run_second_order(m2, [_combo()])


def test_zero_axial_equals_first_order():
    m, L = _column(0.0, 10e3)
    _, out = run_second_order(m, [_combo()])
    u = out[0][1].u.reshape(-1, 6)
    assert u[1][0] == pytest.approx(10e3 * L**3 / (3 * EI), rel=1e-6)


def test_run_analysis_packages_second_order_combinations():
    from steel_engine.analysis.run import run_analysis

    L = 6000.0
    pcr = math.pi**2 * EI / (4 * L**2)
    m, _ = _column(0.3 * pcr, 10e3, L)
    m = m.model_copy(update={"combinations": [_combo()]})
    first = run_analysis(m)
    second = run_analysis(m, second_order=True)
    assert first.analysis == "first_order_linear" and "First-order" in first.label
    assert second.analysis == "second_order_elastic" and "not applied" in second.label
    c1, c2 = first.combinations[0], second.combinations[0]
    assert c2.second_order and c2.amplification > 1.3 and c2.equilibrium.ok
    assert abs(c2.members[0].forces[0][4]) > abs(c1.members[0].forces[0][4]) * 1.3
    # cases stay first-order in both
    assert second.cases[0].displacements == first.cases[0].displacements
