"""Cold-formed purlins and girts: finite strip buckling against plate and
column theory, AISI S100-16 equations (continuity at the regime limits and
hand calculations) and ASCE 7-22 Chapter 30 pressures."""

import itertools
import math

import numpy as np
import pytest

from steel_engine.coldformed import aisi
from steel_engine.coldformed.fsm import CrossSection, Strip, load_factor, refine_minimum
from steel_engine.coldformed.purlin import PurlinInput, buckling_factors, design_purlin
from steel_engine.core.units import MM_PER_FOOT, psf_to_kpa
from steel_engine.loads import wind_cc as cc
from steel_engine.loads.wind import velocity_pressure
from steel_engine.materials import material_by_id
from steel_engine.model.elements import ColdFormedSection
from steel_engine.sections.cold_formed import cold_formed_properties

E, NU = aisi.E, aisi.NU
DP = math.pi**2 * E / (12 * (1 - NU**2))  # plate buckling stress / k / (t/b)^2


def _plate(b=100.0, t=1.0, n=10):
    nodes = np.array([[x, 0.0] for x in np.linspace(0, b, n + 1)])
    strips = tuple(Strip(i, i + 1, t) for i in range(n))
    # simply supported long edges: w held; v held at one node against rigid sliding
    return CrossSection(nodes, strips, E, NU, ((0, 2), (n, 2)))


def test_plate_buckling_uniform_compression_k4():
    sec = _plate()
    f = load_factor(sec, np.ones(11), 100.0)  # one half-wave per width
    assert f == pytest.approx(4.0 * DP * (1 / 100) ** 2, rel=1e-4)


def test_plate_buckling_pure_bending_k23_9():
    sec = _plate(n=20)
    stress = np.linspace(1, -1, 21)
    a, f = refine_minimum(sec, stress, 70.0, 1.6)
    # classical k = 23.9 at a half-wavelength of about 2/3 of the width
    assert f / (DP * (1 / 100) ** 2) == pytest.approx(23.9, rel=5e-3)
    assert a == pytest.approx(66.7, rel=0.05)


def test_long_column_matches_euler():
    # doubly symmetric I of plates: weak-axis flexural buckling at long wavelength
    bf, hw, t = 100.0, 200.0, 2.0
    pts = [
        (-bf / 2, hw / 2),
        (0, hw / 2),
        (bf / 2, hw / 2),
        (0, -hw / 2),
        (-bf / 2, -hw / 2),
        (bf / 2, -hw / 2),
    ]
    nodes, strips = [], []

    def line(p, q, n):
        i0 = len(nodes)
        for k in range(n + 1):
            nodes.append((p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n))
        return list(range(i0, i0 + n + 1))

    top = line(pts[0], pts[2], 8)
    bot = line(pts[4], pts[5], 8)
    i0 = len(nodes)
    for k in range(1, 16):  # web interior nodes; the ends are the flange mid-nodes
        nodes.append((0.0, hw / 2 - hw * k / 16))
    web = [top[4], *range(i0, i0 + 15), bot[4]]
    for seq in (top, bot, web):
        strips += [Strip(a, b, t) for a, b in itertools.pairwise(seq)]
    sec = CrossSection(np.array(nodes), tuple(strips), E, NU)
    A = 2 * bf * t + hw * t
    Iy = 2 * t * bf**3 / 12
    a = 20_000.0
    f = load_factor(sec, np.ones(len(nodes)), a)
    assert f == pytest.approx(math.pi**2 * E * Iy / (A * a**2), rel=1e-2)


def test_aisi_regime_continuity():
    fy = 345.0
    assert aisi.global_stress(2.78 * fy, fy)[0] == pytest.approx(fy, rel=2e-4)
    assert aisi.global_stress(0.56 * fy * (1 + 1e-9), fy)[0] == pytest.approx(0.56 * fy, rel=1e-3)
    my = 1e7
    assert aisi.local_dsm(my, my / 0.776**2 * (1 - 1e-12))[0] == pytest.approx(my, rel=1e-3)
    assert aisi.distortional_dsm(my, my / 0.673**2 * (1 - 1e-12))[0] == pytest.approx(my, rel=1e-3)
    # F3.2.1-2 and F4.1-2 by hand
    assert aisi.local_dsm(my, 0.5 * my)[0] == pytest.approx((1 - 0.15 * 0.5**0.4) * 0.5**0.4 * my)
    assert aisi.distortional_dsm(my, 0.5 * my)[0] == pytest.approx(
        (1 - 0.22 * 0.5**0.5) * 0.5**0.5 * my
    )


def test_shear_g2():
    fy = 345.0
    s = aisi.shear(190.0, 2.0, fy)
    vy = 0.6 * 190 * 2 * fy
    vcr = 190 * 2 * DP * 5.34 * (2 / 190) ** 2
    assert s.details["Vy"] == pytest.approx(vy) and s.details["Vcr"] == pytest.approx(vcr)
    lam = math.sqrt(vy / vcr)
    expect = vy if lam <= 0.815 else (0.815 * math.sqrt(vcr * vy) if lam <= 1.227 else vcr)
    assert s.nominal == pytest.approx(expect)
    assert (s.phi, s.omega) == (0.95, 1.60)
    # G2.1-2a meets G2.1-1 and G2.1-3a at its limits
    assert 0.815 * math.sqrt(vy * vy / 0.815**2) == pytest.approx(vy)
    assert 0.815 * math.sqrt((vy / 1.227**2) * vy) == pytest.approx(vy / 1.227**2, rel=2e-3)


def test_ltb_stress_formulas():
    # F2.1.3-2 by hand
    assert aisi.fcre_z(5e4, 200, 4e5, 3000, 1.0) == pytest.approx(
        math.pi**2 * E * 200 * 4e5 / (2 * 5e4 * 3000**2)
    )
    assert aisi.cb(1, 0.75, 1, 0.75) == pytest.approx(12.5 / 11.0)


def test_cc_pressures_figures_and_minimum():
    # end points and log interpolation of Figure 30.3-2A zone 2
    assert cc.gcp(cc.ROOF_A["2"], 10) == -2.3 and cc.gcp(cc.ROOF_A["2"], 1000) == -1.4
    mid = math.sqrt(10 * 500)
    assert cc.gcp(cc.ROOF_A["2"], mid) == pytest.approx(-1.85)
    assert cc.roof_curves(15)[0] == "Figure 30.3-2B"
    r = cc.cc_pressures(
        "roof", v_mps=45, exposure="C", enclosure="enclosed", eave_mm=7000, ridge_mm=8200,
        theta_deg=5.7, span_mm=6000, spacing_mm=1500,
    )  # fmt: skip
    q = velocity_pressure(7000, 45, "C").q_kpa  # h = eave height for theta <= 10
    assert r.qh_kpa == pytest.approx(q)
    area_ft2 = 6000 * 2000 / MM_PER_FOOT**2  # width = max(spacing, span / 3)
    z2 = next(z for z in r.zones if z.zone == "2")
    assert z2.gcp_neg == pytest.approx(cc.gcp(cc.ROOF_A["2"], area_ft2))
    assert z2.p_out == pytest.approx(q * 0.85 * (z2.gcp_neg - 0.18))
    # positive pressure is governed by the 16 psf minimum
    assert z2.p_in == pytest.approx(psf_to_kpa(16.0))
    w = cc.cc_pressures(
        "wall", v_mps=45, exposure="C", enclosure="enclosed", eave_mm=7000, ridge_mm=8200,
        theta_deg=5.7, span_mm=6000, spacing_mm=1500,
    )  # fmt: skip
    z5 = next(z for z in w.zones if z.zone == "5")
    assert z5.gcp_neg == pytest.approx(0.9 * cc.gcp(cc.WALL["5"], area_ft2))


Z200 = ColdFormedSection(kind="cf_lipped_z", id="Z", D=200, B=70, lip=20, t=2.0, R=3)


def _run(**kw):
    base = {
        "section": Z200, "span": 6000, "spacing": 1500, "dead_kpa": 0.15, "live_kpa": 0.57,
        "wind_in_kpa": 0.77, "wind_out_kpa": -1.85, "bridging": 1,
    }  # fmt: skip
    return design_purlin(PurlinInput(**(base | kw)))


def test_purlin_gravity_demand_and_strength():
    r = _run(slope_deg=0.0, wind_in_kpa=0.0, wind_out_kpa=0.0)
    props = cold_formed_properties(Z200)
    sw = props.weight_per_m * 9.80665 / 1000
    w = 1.2 * (0.15e-3 * 1500 + sw) + 1.6 * 0.57e-3 * 1500
    fx = next(c for c in r.checks if c.name == "flexure_in")
    assert fx.demand == pytest.approx(w * 6000**2 / 8, rel=1e-3)
    my = props.Sx * material_by_id("A653-SS50-1").Fy
    b = buckling_factors("cf_lipped_z", 200, 70, 20, 2.0, 3)
    mnl = aisi.local_dsm(my, b["local_stress"] * props.Sx)[0]
    mnd = aisi.distortional_dsm(my, b["dist_stress"] * props.Sx)[0]
    assert fx.capacity == pytest.approx(0.9 * min(mnl, mnd), rel=1e-4)
    v = next(c for c in r.checks if c.name == "shear")
    assert v.demand == pytest.approx(w * 6000 / 2, rel=1e-3)


def test_purlin_uplift_r_method_and_ltb():
    ltb = _run()
    r = _run(r_method=True, insulation_mm=50)
    out = next(c for c in r.checks if c.name == "flexure_out")
    assert out.clause.startswith("I6.2.1")
    assert out.details["R"] == pytest.approx(0.65 * (1 - 0.0004 * 50))  # 165 < d <= 216
    lt = next(c for c in ltb.checks if c.name == "flexure_out")
    assert lt.details["Lb"] == pytest.approx(3000) and lt.details["Cb"] > 1.0
    # a 350 mm deep member is outside I6.2.1: falls back to LTB with a warning
    deep = ColdFormedSection(kind="cf_lipped_z", id="Z", D=350, B=90, lip=25, t=3.0, R=4)
    r2 = _run(section=deep, r_method=True)
    assert any("not applicable" in w for w in r2.warnings)


def test_outside_dsm_limits_is_not_designed():
    thin = ColdFormedSection(kind="cf_lipped_c", id="C", D=400, B=60, lip=15, t=1.0, R=2)
    r = _run(section=thin)
    assert r.status == "NOT_APPLICABLE" and "h/t" in r.warnings[0]


def test_effective_inertia():
    assert aisi.effective_inertia(1e6, 1e5, 1e9, 1e9) == 1e6
    m, mcrl = 1e7, 2e6  # slender: Md < M
    md = aisi.local_dsm(m, mcrl)[0]
    assert aisi.effective_inertia(1e6, m, mcrl, None) == pytest.approx(1e6 * md / m)
