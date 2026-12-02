"""Member design with the Direct Analysis Method against hand calculations."""

import math

import pytest
from test_analysis_linear import FIXED, SEC, model

from steel_engine.analysis.linear import AnalysisError, build
from steel_engine.design import aisc360 as A
from steel_engine.design.members import (
    NOTIONAL_RATIO,
    STIFFNESS_FACTOR,
    DesignError,
    dam_variants,
    run_design,
)
from steel_engine.materials import material_by_id
from steel_engine.sections.built_up import built_up_i_properties

MAT = material_by_id("A992")
S = A.i_section(built_up_i_properties(SEC))
L, W = 6000.0, -20.0  # N/mm (20 kN/m) downward


def _beam(method="LRFD", factor=1.2, lb=None, extra_cases=(), extra_factors=None):
    m = model(
        {1: (0, 0, 0), 2: (L, 0, 0)},
        {1: (1, 2, {"role": "beam"})},
        [
            {"node": 1, "ux": True, "uz": True},
            {"node": 2, "ux": False, "uz": True},
        ],
        [
            {
                "id": "D",
                "type": "D",
                "member_loads": [{"member": 1, "direction": "GZ", "w1": W}],
            },
            *extra_cases,
        ],
        plane="XZ",
        combinations=[
            {
                "id": "C1",
                "method": method,
                "factors": {"D": factor, **(extra_factors or {})},
            }
        ],
    )
    if lb is not None:
        m = m.model_validate(
            {
                **m.model_dump(),
                "member_design": [{"member": 1, "lb_pos": lb, "lb_neg": lb, "lc_minor": lb}],
            }
        )
    return m


def _check(md, name):
    return next(c for c in md.checks if c.name == name)


def test_simple_beam_flexure_lrfd_matches_hand_calculation():
    r = run_design(_beam(lb=L / 2), "LRFD")
    assert r.status == "NOT_VALIDATED" or A.AISC360_VERIFIED
    md = r.members[0]
    fx = _check(md, "flexure_major")
    mu = 1.2 * abs(W) * L**2 / 8
    assert fx.demand == pytest.approx(mu, rel=1e-4)
    assert fx.x == pytest.approx(L / 2)
    # Lb = L/2: segment from support to midspan, M = wx(L-x)/2 sampled at quarter points
    m = [1.2 * abs(W) * x * (L - x) / 2 for x in (750.0, 1500.0, 2250.0)]
    cb = A.cb(mu, *m)
    phi_mn = A.flexure_major(S, MAT.E, MAT.Fy, L / 2, cb).available("LRFD")
    assert fx.capacity == pytest.approx(phi_mn, rel=1e-6)
    assert fx.details["Cb"] == pytest.approx(cb, rel=1e-4)
    assert md.ratio == pytest.approx(max(c.ratio for c in md.checks), rel=1e-3)
    v = _check(md, "shear_major")
    assert v.demand == pytest.approx(1.2 * abs(W) * L / 2, rel=1e-3)
    assert md.status == ("PASS" if md.ratio <= 1 else "FAIL")


def test_asd_divides_by_omega_and_runs_at_1_6_times_the_loads():
    lrfd = run_design(_beam(lb=L), "LRFD").members[0]
    asd = run_design(_beam(method="ASD", factor=1.0, lb=L), "ASD").members[0]
    f_l, f_a = _check(lrfd, "flexure_major"), _check(asd, "flexure_major")
    assert f_a.demand == pytest.approx(f_l.demand / 1.2, rel=1e-4)
    assert f_a.capacity == pytest.approx(f_l.capacity / 0.9 / 1.67, rel=1e-6)


def test_dam_variants_and_notional_loads():
    gravity = _beam()
    sm = build(gravity)
    v = dam_variants(gravity, list(gravity.combinations), sm)
    assert [r.id for _, r, _ in v] == ["C1 N+X", "C1 N-X"]
    assert all(n.ratio == pytest.approx(0.003) for _, _, n in v)
    assert NOTIONAL_RATIO == pytest.approx(0.003) and STIFFNESS_FACTOR == 0.8
    wind = {
        "id": "W",
        "type": "W",
        "nodal_loads": [{"node": 2, "fx": -5000.0}],
    }
    lateral = _beam(extra_cases=[wind], extra_factors={"W": 1.0})
    v = dam_variants(lateral, list(lateral.combinations), build(lateral))
    assert [(r.id, n.dx) for _, r, n in v] == [("C1", -1.0)]
    asd = _beam(method="ASD", factor=1.0)
    (_, run, _), _ = dam_variants(asd, list(asd.combinations), build(asd))
    assert run.factors == {"D": 1.6}


def test_cantilever_column_notional_load_and_reduced_stiffness():
    h, p = 5000.0, 300e3
    m = model(
        {1: (0, 0, 0), 2: (0, 0, h)},
        {1: (1, 2, {})},
        [{"node": 1, **FIXED}],
        [{"id": "D", "type": "D", "nodal_loads": [{"node": 2, "fz": -p}]}],
        plane="XZ",
        combinations=[{"id": "C1", "method": "LRFD", "factors": {"D": 1.0}}],
    )
    md = run_design(m, "LRFD").members[0]
    fx = _check(md, "flexure_major")
    # base moment: notional H = 0.003 P, amplified by P-Delta with 0.8 EI
    ei = 0.8 * MAT.E * SEC_IX
    k = math.sqrt(p / ei)
    hn = NOTIONAL_RATIO * p
    exact = hn / k * math.tan(k * h)  # H tan(kL)/k: cantilever under P and H
    assert fx.demand == pytest.approx(exact, rel=5e-3)
    comp = _check(md, "compression")
    assert comp.demand == pytest.approx(p, rel=1e-6)
    assert comp.capacity == pytest.approx(
        A.compression(S, MAT.E, MAT.G, MAT.Fy, h, h, h).available("LRFD")
    )


SEC_IX = built_up_i_properties(SEC).Ix


def test_errors():
    m = _beam()
    with pytest.raises(DesignError, match="ASD"):
        run_design(m, "ASD")
    h = 8000.0
    pcr = math.pi**2 * 0.8 * MAT.E * SEC_IX / (4 * h**2)
    col = model(
        {1: (0, 0, 0), 2: (0, 0, h)},
        {1: (1, 2, {})},
        [{"node": 1, **FIXED}],
        [{"id": "D", "type": "D", "nodal_loads": [{"node": 2, "fz": -1.1 * pcr}]}],
        plane="XZ",
        combinations=[{"id": "C1", "method": "LRFD", "factors": {"D": 1.0}}],
    )
    with pytest.raises(AnalysisError, match="unstable"):
        run_design(col, "LRFD")


def test_serviceability_vertical_deflection_and_drift():
    from steel_engine.design.serviceability import ServiceabilityLimits, check_serviceability

    live = {"id": "L", "type": "L", "member_loads": [{"member": 1, "direction": "GZ", "w1": W}]}
    m = _beam(extra_cases=[live], extra_factors={"L": 1.6})
    checks = check_serviceability(m, ServiceabilityLimits(vertical_ratio=360))
    (c,) = checks
    delta = 5 * abs(W) * L**4 / (384 * MAT.E * SEC_IX)
    assert c.kind == "vertical" and c.case == "L"
    assert c.value == pytest.approx(delta, rel=1e-3)
    assert c.limit == pytest.approx(L / 360, rel=1e-3)
    assert c.status == ("PASS" if delta <= L / 360 else "FAIL")
    h, hw = 5000.0, 10e3
    col = model(
        {1: (0, 0, 0), 2: (0, 0, h)},
        {1: (1, 2, {"role": "column"})},
        [{"node": 1, **FIXED}],
        [{"id": "W", "type": "W", "nodal_loads": [{"node": 2, "fx": hw}]}],
        plane="XZ",
    )
    (d,) = check_serviceability(col, ServiceabilityLimits(drift_ratio=150, wind_factor=0.5))
    assert d.kind == "drift"
    assert d.value == pytest.approx(0.5 * hw * h**3 / (3 * MAT.E * SEC_IX), rel=1e-3)
    assert d.limit == pytest.approx(h / 150, rel=1e-3)
    assert ServiceabilityLimits.from_settings({"drift_ratio": 60, "x": 1}).drift_ratio == 60


def test_cantilever_takes_cb_one():
    """F1(c): a cantilever with an unbraced free end has Cb = 1.0."""
    lc = 3000.0
    m = model(
        {1: (0, 0, 0), 2: (lc, 0, 0)},
        {1: (1, 2, {"role": "beam"})},
        [{"node": 1, **FIXED}],
        [{"id": "D", "type": "D", "member_loads": [{"member": 1, "direction": "GZ", "w1": W}]}],
        plane="XZ",
        combinations=[{"id": "C1", "method": "LRFD", "factors": {"D": 1.0}}],
    )
    md = run_design(m, "LRFD").members[0]
    fx = _check(md, "flexure_major")
    assert fx.details["Cb"] == 1.0
    assert fx.capacity == pytest.approx(
        A.flexure_major(S, MAT.E, MAT.Fy, lc, 1.0).available("LRFD"), rel=1e-6
    )
    assert any("cantilever" in n for n in md.notes)
