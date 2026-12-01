"""Built-up I-section properties vs. hand calculation and an independent
finite-element section analysis (sectionproperties, MIT licence)."""

import pytest

from steel_engine.model.elements import BuiltUpISection
from steel_engine.sections.built_up import built_up_i_properties

sp = pytest.importorskip("sectionproperties")
from sectionproperties.analysis.section import Section
from sectionproperties.pre.library.steel_sections import mono_i_section

CASES = [
    BuiltUpISection(id="s1", d=600, bf_top=250, tf_top=16, bf_bot=250, tf_bot=16, tw=8),
    BuiltUpISection(id="s2", d=900, bf_top=300, tf_top=20, bf_bot=300, tf_bot=20, tw=10),
    BuiltUpISection(id="s3", d=500, bf_top=200, tf_top=12, bf_bot=300, tf_bot=20, tw=8),
    BuiltUpISection(id="s4", d=300, bf_top=150, tf_top=10, bf_bot=150, tf_bot=10, tw=6),
]


def test_hand_calculation_doubly_symmetric():
    # d=600, flanges 250x16, web 568x8 (hand calculated)
    p = built_up_i_properties(CASES[0])
    assert p.A == pytest.approx(2 * 250 * 16 + 568 * 8)  # 12544
    ix = 2 * (250 * 16**3 / 12 + 250 * 16 * 292**2) + 8 * 568**3 / 12
    assert p.Ix == pytest.approx(ix)
    assert p.Sx == pytest.approx(ix / 300)
    assert p.Zx == pytest.approx(2 * 250 * 16 * 292 + 8 * 284**2)
    assert p.Cw == pytest.approx((2 * 16 * 250**3 / 12) * 584**2 / 4)
    assert p.Sx_top == pytest.approx(p.Sx_bot)


@pytest.fixture(scope="module")
def fe_results():
    out = {}
    for sec in CASES:
        geom = mono_i_section(
            d=sec.d,
            b_t=sec.bf_top,
            b_b=sec.bf_bot,
            t_ft=sec.tf_top,
            t_fb=sec.tf_bot,
            t_w=sec.tw,
            r=0,
            n_r=1,
        )
        geom.create_mesh(mesh_sizes=[min(sec.tw, sec.tf_top, sec.tf_bot) ** 2])
        s = Section(geometry=geom)
        s.calculate_geometric_properties()
        s.calculate_warping_properties()
        s.calculate_plastic_properties()
        out[sec.id] = s
    return out


@pytest.mark.parametrize("sec", CASES, ids=lambda s: s.id)
def test_against_finite_element_section_analysis(sec, fe_results):
    fe = fe_results[sec.id]
    p = built_up_i_properties(sec)
    ixx, iyy, _ = fe.get_ic()
    zxx, zyy = fe.get_s()
    sxx_plus, sxx_minus, syy_plus, _ = fe.get_z()
    assert p.A == pytest.approx(fe.get_area(), rel=1e-6)
    assert p.Ix == pytest.approx(ixx, rel=1e-6)
    assert p.Iy == pytest.approx(iyy, rel=1e-6)
    assert p.Sx_top == pytest.approx(sxx_plus, rel=1e-6)
    assert p.Sx_bot == pytest.approx(sxx_minus, rel=1e-6)
    assert p.Sy == pytest.approx(syy_plus, rel=1e-6)
    assert p.Zx == pytest.approx(zxx, rel=1e-6)
    assert p.Zy == pytest.approx(zyy, rel=1e-6)
    # Thin-walled approximations: tolerance stated in the docstring of built_up.py
    assert p.J == pytest.approx(fe.get_j(), rel=0.05)
    assert p.Cw == pytest.approx(fe.get_gamma(), rel=0.03)
