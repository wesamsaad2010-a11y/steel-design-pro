"""Connection limit states (AISC 360-22 Chapter J) against hand calculations."""

import math

import pytest

from steel_engine.connections import chapter_j as j
from steel_engine.connections.base_plate import BasePlateInput, design_base_plate
from steel_engine.connections.gusset import GussetInput, design_gusset
from steel_engine.connections.shear_tab import ShearTabInput, design_shear_tab
from steel_engine.core.units import MPA_PER_KSI
from steel_engine.materials import material_by_id

KSI = MPA_PER_KSI


def test_table_values():
    m20 = j.BOLT_SIZES["M20"]
    assert (m20.d, m20.hole, m20.edge_min, m20.tb_120) == (20, 22, 26, 142e3)
    assert j.BOLT_SIZES['3/4"'].hole == pytest.approx(13 / 16 * 25.4)
    fnt, fnv = j.bolt_stresses("120", threads_excluded=False)
    assert (fnt, fnv) == (pytest.approx(90 * KSI), pytest.approx(54 * KSI))
    assert j.bolt_stresses("150", True)[1] == pytest.approx(84 * KSI)
    assert j.threaded_part_stresses(400) == (300, 180)
    assert [j.fillet_min_size(t) for t in (6, 10, 16, 25)] == [3, 5, 6, 8]
    assert j.fillet_max_size(5) == 5 and j.fillet_max_size(10) == 8


def test_bolt_shear_tension_and_combined():
    fnt, fnv = j.bolt_stresses("120", False)
    ab = math.pi * 20**2 / 4
    s = j.bolt_shear(20, fnv, planes=2)
    assert s.available("LRFD") == pytest.approx(0.75 * fnv * ab * 2)
    assert s.available("ASD") == pytest.approx(fnv * ab * 2 / 2.0)
    assert j.bolt_shear(20, fnv, long_joint=True).nominal == pytest.approx(0.833 * fnv * ab)
    # J3-3a: no shear gives Fnt; frv at the available shear stress gives 0.3Fnt
    assert j.bolt_tension_with_shear(20, fnt, fnv, 0.0, "LRFD").details["F'nt"] == fnt
    frv = 0.75 * fnv
    assert j.bolt_tension_with_shear(20, fnt, fnv, frv, "LRFD").details["F'nt"] == pytest.approx(
        0.3 * fnt
    )
    assert j.bolt_tension_with_shear(20, fnt, fnv, fnv / 2.0, "ASD").details[
        "F'nt"
    ] == pytest.approx(0.3 * fnt)


def test_slip_and_bearing():
    s = j.slip_resistance(142e3, "standard", "A", planes=1)
    assert s.nominal == pytest.approx(0.30 * 1.13 * 142e3) and s.phi == 1.0
    assert j.slip_resistance(142e3, "long_slot").omega == 2.14
    # J3-5a: half the clamping force used up by tension
    half = j.slip_resistance(142e3, tension=0.5 * 1.13 * 142e3, method="LRFD")
    assert half.details["ksc"] == pytest.approx(0.5)
    fu = 450.0
    b = j.bearing_tearout(20, 10, fu, lc=50)  # bearing governs: 2.4dtFu < 1.2lctFu
    assert b.nominal == pytest.approx(2.4 * 20 * 10 * fu) and "J3-6a" in b.clause
    t = j.bearing_tearout(20, 10, fu, lc=15, deformation=False)
    assert t.nominal == pytest.approx(1.5 * 15 * 10 * fu) and "J3-6d" in t.clause


def test_welds():
    fexx = 70 * KSI
    w = j.fillet_strength(6, 100, fexx)
    assert w.nominal == pytest.approx(0.6 * fexx * 0.707 * 6 * 100)
    assert w.available("LRFD") == pytest.approx(0.75 * w.nominal)
    assert j.fillet_strength(6, 100, fexx, 90).details["kds"] == pytest.approx(1.5)
    # J2-1 for end-loaded welds over 100w, 180w over 300w
    assert j.fillet_strength(5, 1000, fexx).details["le"] == pytest.approx(
        1000 * (1.2 - 0.002 * 200)
    )
    assert j.fillet_strength(5, 2000, fexx).details["le"] == pytest.approx(900)


def test_elements_and_concrete():
    assert j.block_shear(1000, 800, 300, 345, 450).nominal == pytest.approx(
        min(0.6 * 450 * 800, 0.6 * 345 * 1000) + 450 * 300
    )
    assert j.compression_element(1000, 345, 25 * 3, 3).nominal == pytest.approx(345 * 1000)
    c = j.compression_element(1000, 345, 60 * 3, 3)
    fe = math.pi**2 * j.E / 60**2
    assert c.nominal == pytest.approx(0.658 ** (345 / fe) * 345 * 1000)
    assert j.concrete_bearing(1e5, 1e5, 30).nominal == pytest.approx(0.85 * 30 * 1e5)
    assert j.concrete_bearing(1e5, 9e5, 30).nominal == pytest.approx(1.7 * 30 * 1e5)  # capped
    assert j.concrete_bearing(1e5, 2e5, 30).phi == 0.65


def test_j10_continuity():
    args = {"tw": 8.0, "tf": 12.0, "d": 400.0, "fyw": 345.0}
    a = j.web_local_crippling(lb=80.0, distance_from_end=0.0, **args).nominal  # lb/d = 0.2
    b = j.web_local_crippling(lb=80.0 + 1e-9, distance_from_end=0.0, **args).nominal
    assert a == pytest.approx(b)
    far = j.web_local_crippling(lb=80.0, distance_from_end=500.0, **args).nominal
    assert far == pytest.approx(2 * a)
    assert j.web_local_yielding(8, 25, 100, 345).nominal == pytest.approx(345 * 8 * (125 + 100))
    pz = j.panel_zone_shear(345, 400, 10, 0.0, 1e6, "LRFD")
    assert pz.nominal == pytest.approx(0.6 * 345 * 400 * 10)
    assert j.panel_zone_shear(345, 400, 10, 0.5e6, 1e6, "ASD").nominal == pytest.approx(
        0.6 * 345 * 4000 * (1.4 - 0.8)
    )


def _tab(**kw):
    base = {"shear": 100e3, "beam_web": 8.0, "support_thickness": 12.0}
    return design_shear_tab(ShearTabInput(**(base | kw)))


def test_plate_flexure_regimes():
    fy, t, d = 345.0, 10.0, 300.0
    mp = fy * t * d**2 / 4
    assert j.plate_flexure(t, d, fy).nominal == pytest.approx(mp)
    lim1 = 0.08 * j.E / fy * t**2 / d
    lim2 = 1.9 * j.E / fy * t**2 / d
    # at 0.08E/Fy, F11-3 gives 1.498My against Mp = 1.5My (rounded constants);
    # F11-3 and F11-4 both give 1.0My at 1.9E/Fy
    assert j.plate_flexure(t, d, fy, lb=lim1 * 1.0001).nominal == pytest.approx(mp, rel=2e-3)
    a = j.plate_flexure(t, d, fy, lb=lim2).nominal
    b = j.plate_flexure(t, d, fy, lb=lim2 * 1.0001).nominal
    assert a == pytest.approx(b, rel=2e-3)


def test_shear_tab_hand_calculation():
    r = _tab()
    bolts = next(c for c in r.checks if c.name == "bolts")
    # 3 bolts at 75 mm, e = 75 mm: Rv = 33.3 kN, Rh = V e ymax / sum y^2 = 50 kN
    assert bolts.details["Rv"] == pytest.approx(100e3 / 3)
    assert bolts.details["Rh"] == pytest.approx(100e3 * 75 * 75 / (2 * 75**2))
    assert bolts.demand == pytest.approx(math.hypot(100e3 / 3, 50e3))
    pl = material_by_id("A572-50")
    lp = 2 * 75 + 80
    sy = next(c for c in r.checks if c.name == "plate_shear_yielding")
    assert sy.capacity == pytest.approx(0.6 * pl.Fy * lp * 10)
    fy = next(c for c in r.checks if c.name == "plate_flexure")
    # Lb d / t^2 = 75 x 230 / 100 = 172.5 > 0.08E/Fy: F11-3 with Cb = 1
    slender = 75 * lp / 10**2
    mn = (1.52 - 0.274 * slender * pl.Fy / j.E) * pl.Fy * 10 * lp**2 / 6
    assert "F11-3" in fy.clause
    assert fy.demand == pytest.approx(100e3 * 75) and fy.capacity == pytest.approx(0.9 * mn)
    assert r.status in ("PASS", "FAIL") and not r.not_checked
    # too small a weld is reported
    assert any("Table J2.4" in w for w in _tab(weld=3.0).warnings)
    assert _tab(shear=400e3).status == "FAIL"


def test_gusset_whitmore_and_block_shear():
    r = design_gusset(
        GussetInput(
            tension=300e3,
            compression=200e3,
            brace_thickness=10.0,
            weld_length=250.0,
            support_thickness=16.0,
        )
    )
    lw = 70 + 2 * 140 * math.tan(math.radians(30))
    assert r.geometry["Lw"] == pytest.approx(lw)
    gm = material_by_id("A572-50")
    ty = next(c for c in r.checks if c.name == "gusset_tension_yielding")
    assert ty.capacity == pytest.approx(0.9 * gm.Fy * lw * 12)
    bs = next(c for c in r.checks if c.name == "gusset_block_shear")
    agv = 2 * (40 + 140) * 12
    anv = agv - 2 * 2.5 * 24 * 12
    ant = (70 - 24) * 12
    assert bs.details["Agv"] == pytest.approx(agv) and bs.details["Anv"] == pytest.approx(anv)
    assert bs.details["Ant"] == pytest.approx(ant)
    comp = next(c for c in r.checks if c.name == "gusset_compression")
    assert "E3-2" in comp.clause  # Lc/r = 43 > 25: Chapter E
    assert comp.details["Lc/r"] == pytest.approx(150 / (12 / math.sqrt(12)))


def test_base_plate_is_incomplete_until_dg1_and_aci():
    r = design_base_plate(
        BasePlateInput(compression=500e3, tension=100e3, shear=40e3, plate_b=300, plate_n=400,
                       plate_thickness=20, pedestal_b=500, pedestal_n=600)
    )  # fmt: skip
    assert r.status == "INCOMPLETE" and len(r.not_checked) == 2
    cb = next(c for c in r.checks if c.name == "concrete_bearing")
    a1 = 300 * 400
    k = min(500 / 300, 600 / 400)
    assert cb.capacity == pytest.approx(0.65 * min(0.85 * 28 * a1 * k, 1.7 * 28 * a1))
    rt = next(c for c in r.checks if c.name == "rod_tension")
    assert rt.capacity == pytest.approx(0.75 * 0.75 * 58 * KSI * math.pi * 24**2 / 4)
    assert any(c.name == "rod_tension_with_shear" for c in r.checks)
