"""Phase 6B: extended end plates (AISC DG4 2nd ed.), base plate bending
(AISC DG1 2nd ed.) and anchorage in concrete (ACI 318-19 Chapter 17).

The DG4 values are those of its Chapter 4 worked examples (W21x55 beam,
W14x109 column). Differences from the published bolt shear and net areas
come from AISC 360-22 hole sizes and Table J3.2, so only quantities that do
not depend on them are compared.
"""

import math

import pytest

from steel_engine.connections import anchors_aci as aci
from steel_engine.connections.base_plate import BasePlateInput, design_base_plate
from steel_engine.connections.common import ConnectionError
from steel_engine.connections.end_plate import EndPlateInput, design_end_plate
from steel_engine.core.units import MM_PER_INCH as IN
from steel_engine.core.units import MPA_PER_KSI as KSI
from steel_engine.core.units import N_PER_KIP as KIP

KIN = KIP * IN

W21_W14 = {
    "beam_depth": 20.8 * IN,
    "beam_flange_width": 8.22 * IN,
    "beam_flange_thickness": 0.522 * IN,
    "beam_web": 0.375 * IN,
    "beam_material": "A992",
    "plate_width": 9 * IN,
    "plate_material": "A572-50",
    "gauge": 5.5 * IN,
    "pf_outer": 2 * IN,
    "pf_inner": 2 * IN,
    "edge": 1.625 * IN,
    "web_weld": 8,
    "shear": 40 * KIP,
    "column_depth": 14.3 * IN,
    "column_flange_width": 14.6 * IN,
    "column_flange_thickness": 0.86 * IN,
    "column_web": 0.525 * IN,
    "column_k": 1.46 * IN,
    "column_material": "A992",
}


def _check(r, name):
    return next(c for c in r.checks if c.name == name)


def test_dg4_4e_example_a():
    inp = EndPlateInput(
        **W21_W14, moment=8039 * KIN, plate_thickness=1.25 * IN, bolt='1-1/4"', bolt_group="150"
    )
    r = design_end_plate(inp)
    g = r.geometry
    assert g["Mnp"] / KIN == pytest.approx(11251, rel=1e-3)
    assert g["Yp"] / IN == pytest.approx(148.2, abs=0.1)
    assert g["tp_req"] / IN == pytest.approx(1.19, abs=0.01)
    assert g["Ffu"] / KIP == pytest.approx(396, abs=1)
    assert g["Yc"] / IN == pytest.approx(170.1, abs=0.1)
    assert _check(r, "column_web_yielding").capacity / KIP == pytest.approx(309, abs=1)
    assert _check(r, "column_web_buckling").capacity / KIP == pytest.approx(330, abs=1)
    assert _check(r, "column_web_crippling").capacity / KIP == pytest.approx(268, abs=1)
    assert _check(r, "extension_shear_yielding").capacity / KIP == pytest.approx(304, abs=1)
    # unstiffened column flange fails, as in the example: stiffeners needed
    assert _check(r, "column_flange_yielding").ratio > 1 and r.status == "FAIL"
    st = design_end_plate(
        inp.model_copy(update={"column_stiffened": True, "column_stiffener_thickness": 0.5 * IN})
    )
    assert st.geometry["Yc"] / IN == pytest.approx(309.1, abs=0.2)
    assert any("Design Guide 13" in n for n in st.not_checked)


def test_dg4_4e_example_b_passes():
    r = design_end_plate(
        EndPlateInput(
            **W21_W14, moment=4000 * KIN, plate_thickness=0.875 * IN, bolt='1"', bolt_group="120"
        )
    )
    assert r.geometry["Mnp"] / KIN == pytest.approx(5735, rel=1e-3)
    assert _check(r, "bolt_rupture").capacity / KIN == pytest.approx(4301, rel=1e-3)
    assert r.geometry["tp_req"] / IN == pytest.approx(0.85, abs=0.01)
    assert _check(r, "extension_shear_yielding").capacity / KIP == pytest.approx(213, abs=1)
    assert _check(r, "column_web_yielding").capacity / KIP == pytest.approx(289, abs=1)
    assert r.status == "PASS"


def test_dg4_4es_and_8es():
    es = design_end_plate(
        EndPlateInput(
            **W21_W14, configuration="4ES", stiffener_thickness=0.375 * IN, moment=8039 * KIN,
            plate_thickness=1.125 * IN, bolt='1-1/4"', bolt_group="150",
        )
    )  # fmt: skip
    assert es.geometry["Yp"] / IN == pytest.approx(194.6, abs=0.1)
    assert es.geometry["tp_req"] / IN == pytest.approx(1.03, abs=0.01)
    assert _check(es, "stiffener_thickness").demand == pytest.approx(0.375 * IN)
    assert _check(es, "stiffener_buckling").demand == pytest.approx(9.67, abs=0.01)
    base = {**W21_W14, "pf_outer": 1.75 * IN, "pf_inner": 1.75 * IN, "edge": 1.25 * IN}
    e8 = EndPlateInput(
        **base, configuration="8ES", pb=3 * IN, stiffener_thickness=0.5 * IN,
        moment=8083 * KIN, plate_thickness=0.875 * IN, bolt='1"', bolt_group="120",
    )  # fmt: skip
    r = design_end_plate(e8)
    assert r.geometry["Mnp"] / KIN == pytest.approx(11470, rel=1e-3)
    assert r.geometry["Yp"] / IN == pytest.approx(277.6, abs=0.1)
    assert r.geometry["tp_req"] / IN == pytest.approx(0.87, abs=0.01)
    assert r.geometry["Yc"] / IN == pytest.approx(224.6, abs=0.1)
    # hst/ts = 6/0.5 = 12 < 13.4 with ts = 1/2 in.
    assert _check(r, "stiffener_buckling").ratio < 1
    st = design_end_plate(
        e8.model_copy(update={"column_stiffened": True, "column_stiffener_thickness": 0.5 * IN})
    )
    assert st.geometry["Yc"] / IN == pytest.approx(377.7, abs=0.2)


def test_end_plate_splice_and_validation():
    r = design_end_plate(
        EndPlateInput(
            **{**W21_W14, "support": "splice"}, moment=4000 * KIN, plate_thickness=0.875 * IN,
            bolt='1"', bolt_group="120",
        )
    )  # fmt: skip
    assert not any(c.name.startswith("column") for c in r.checks)
    with pytest.raises(ConnectionError):
        design_end_plate(
            EndPlateInput(
                **W21_W14, configuration="8ES", moment=1e8, plate_thickness=20, bolt="M20"
            )
        )
    asd = design_end_plate(
        EndPlateInput(**W21_W14, method="ASD", moment=2600 * KIN, plate_thickness=0.875 * IN,
                      bolt='1"', bolt_group="120")
    )  # fmt: skip
    assert any("NOT VALIDATED" in w for w in asd.warnings)
    assert _check(asd, "bolt_rupture").capacity == pytest.approx(asd.geometry["Mnp"] / 2.0)


def test_dg1_example_4_2_compression():
    # W12 column, N = 20 in., B = 18 in., 24 x 21.6 in. pier, f'c = 3 ksi, Pu = 700 kips
    inp = BasePlateInput(
        compression=700 * KIP, plate_b=18 * IN, plate_n=20 * IN, plate_thickness=1.5 * IN,
        pedestal_b=21.6 * IN, pedestal_n=24 * IN, fc=3 * KSI, column_depth=12.7 * IN,
        column_flange_width=12.2 * IN, column_web=0.39 * IN, rod_gauge=5 * IN,
        rod_pitch=5 * IN, concrete_depth=1500,
    )  # fmt: skip
    r = design_base_plate(inp)
    assert _check(r, "concrete_bearing").capacity / KIP == pytest.approx(716, abs=1)
    pc = _check(r, "plate_bending_compression")
    assert pc.details["m"] / IN == pytest.approx(3.97, abs=0.01)
    assert pc.details["λn'"] / IN == pytest.approx(3.11, abs=0.01)
    # DG1 prints n with B = 18.5 in. (4.37 in.); with B = 18 in., n = 4.12 in.
    n = (18 - 0.8 * 12.2) / 2
    assert pc.details["n"] / IN == pytest.approx(n)
    tmin = n * math.sqrt(2 * 700 / (0.9 * 36 * 18 * 20))
    assert r.geometry["t_min_compression"] / IN == pytest.approx(tmin, rel=2e-3)
    assert r.status == "PASS"


def test_uplift_bending_dg1_example_4_5():
    # T/rod 17.5 kips, rods 4 in. apart around a 0.350 in. web: Mu = 31.9 in-kips,
    # beff = 3.65 in., t_req = 1.04 in. (Fy = 36 ksi)
    r = design_base_plate(
        BasePlateInput(
            tension=4 * 17.5 * KIP, plate_b=14 * IN, plate_n=14 * IN, plate_thickness=1.04 * IN,
            pedestal_b=30 * IN, pedestal_n=30 * IN, column_depth=10.1 * IN,
            column_flange_width=8.02 * IN, column_web=0.35 * IN, rod_gauge=4 * IN,
            rod_pitch=4 * IN, rod_diameter=24, concrete_depth=1500, method="ASD",
        )
    )  # fmt: skip
    c = _check(r, "plate_bending_uplift")
    assert c.details["arm"] / IN == pytest.approx(1.825)
    assert c.details["b_eff"] / IN == pytest.approx(3.65)
    # LRFD ratio = t_req² / t² = 1 at t = 1.04 in.: check the moment per width directly
    assert c.demand * c.details["b_eff"] / KIN == pytest.approx(17.5 * 1.825, rel=1e-6)
    assert any("ACI 318-19" in n for n in r.not_checked)  # ASD: anchorage not checked


def test_aci_anchor_group_hand_calculation():
    g = aci.Group(n_x=2, n_y=2, sx=120, sy=100, bx=500, by=600, hef=300, ha=900)
    # all four edges closer than 1.5hef: hef' = max(ca,max / 1.5, s / 3)
    assert (g.cx, g.cy) == (190, 250)
    h = max(250 / 1.5, 120 / 3)
    assert aci.effective_hef(g) == pytest.approx(h)
    b = aci.breakout_tension(g, 28, cracked=True, supplementary=False)
    anc = (2 * 190 + 120) * (2 * 250 + 100)  # both directions limited by the edges
    assert b.details["ANc"] == pytest.approx(min(anc, 4 * 9 * h**2))
    nb = 10 * math.sqrt(28) * h**1.5
    psi_ed = 0.7 + 0.3 * 190 / (1.5 * h)
    assert b.nominal == pytest.approx(b.details["ANc"] / (9 * h**2) * psi_ed * nb)
    assert b.phi == 0.70
    assert aci.effective_area(24) == pytest.approx(math.pi / 4 * (24 - 0.9743 * 3) ** 2)
    st = aci.steel_tension(24, 250, 400)
    assert st.nominal == pytest.approx(aci.effective_area(24) * 400) and st.phi == 0.75
    assert aci.steel_shear(24, 250, 400, grout_pad=True).nominal == pytest.approx(
        0.6 * 0.8 * aci.effective_area(24) * 400
    )
    assert aci.futa_limited(250, 900) == 475
    assert aci.pullout(670, 28, cracked=False).nominal == pytest.approx(1.4 * 8 * 670 * 28)
    v = aci.breakout_shear(g, 28, 24, along_y=True, cracked=True, supplementary=False)
    ca1 = 250.0
    vb = min(0.6 * (8) ** 0.2 * math.sqrt(24), 3.7) * math.sqrt(28) * ca1**1.5
    avc = (2 * 190 + 120) * min(1.5 * ca1, 900)
    assert v.nominal == pytest.approx(avc / (4.5 * ca1**2) * (0.7 + 0.3 * 190 / 375) * vb)
    assert aci.pryout(g, b).nominal == pytest.approx(2 * b.nominal)
    assert aci.interaction(0.5, 0.15) is None and aci.interaction(0.6, 0.6) == 1.2
    with pytest.raises(ValueError):
        aci.effective_area(25)


def test_base_plate_default_is_complete_in_lrfd():
    r = design_base_plate(
        BasePlateInput(compression=500e3, plate_b=300, plate_n=400, plate_thickness=20,
                       pedestal_b=500, pedestal_n=600)
    )  # fmt: skip
    assert r.status == "PASS" and r.not_checked == []
    with pytest.raises(ConnectionError):
        design_base_plate(
            BasePlateInput(compression=1, plate_b=300, plate_n=400, plate_thickness=20,
                           pedestal_b=500, pedestal_n=600, rods=3)
        )  # fmt: skip
