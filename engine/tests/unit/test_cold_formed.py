"""Cold-formed C/Z gross properties vs. independent closed-form checks."""

import math

import pytest
from pydantic import ValidationError

from steel_engine.model.elements import ColdFormedSection
from steel_engine.sections.cold_formed import cold_formed_properties, thin_walled_J

C200 = ColdFormedSection(kind="cf_lipped_c", id="c", D=200, B=75, lip=20, t=2.0, R=3.0)
Z250 = ColdFormedSection(kind="cf_lipped_z", id="z", D=250, B=80, lip=22, t=2.5, R=3.75)


def developed_area(sec: ColdFormedSection) -> float:
    """Exact area: straight parts plus quarter-annulus bends, (pi/2) t (R + t/2)."""
    c = sec.R + sec.t
    straight = (sec.D - 2 * c) + 2 * (sec.B - 2 * c) + 2 * (sec.lip - c)
    return straight * sec.t + 4 * (math.pi / 2) * sec.t * (sec.R + sec.t / 2)


@pytest.mark.parametrize("sec", [C200, Z250], ids=["C", "Z"])
def test_area_matches_exact_geometry(sec):
    assert cold_formed_properties(sec).A == pytest.approx(developed_area(sec), rel=2e-3)


@pytest.mark.parametrize("sec", [C200, Z250], ids=["C", "Z"])
def test_torsion_constant_matches_thin_walled_theory(sec):
    assert cold_formed_properties(sec).J == pytest.approx(thin_walled_J(sec), rel=0.05)


def test_c_major_axis_inertia_vs_square_corner_model():
    """Centreline model with square corners (AISI linear method, no corner reduction)."""
    sec = C200
    t = sec.t
    h = sec.D - t  # web centreline height
    b = sec.B - t  # flange centreline width
    c = sec.lip - t / 2  # lip centreline length
    ix = (
        t * h**3 / 12
        + 2 * b * t * (h / 2) ** 2
        + 2 * (t * c**3 / 12 + c * t * (h / 2 - c / 2) ** 2)
    )
    # rounded corners remove a little material far from the axis: within 3 %
    assert cold_formed_properties(sec).Ix == pytest.approx(ix, rel=0.03)


def test_c_shear_centre_is_behind_web_and_on_axis():
    p = cold_formed_properties(C200)
    assert p.y0 == pytest.approx(0, abs=0.05)
    assert p.x0 is not None and p.x0 < 0  # opposite side to the flanges
    assert p.Ixy == pytest.approx(0, abs=1e-3 * p.Ix)


def test_z_is_point_symmetric():
    p = cold_formed_properties(Z250)
    assert p.x0 == pytest.approx(0, abs=0.05)
    assert p.y0 == pytest.approx(0, abs=0.05)
    assert abs(p.Ixy) > 0.1 * p.Iy  # principal axes are inclined
    assert p.I1 is not None and p.I2 is not None and p.I1 > p.Ix > p.Iy > p.I2


def test_sectionproperties_warping_vs_dg9_channel_formula():
    """Validates the FE warping method used above against AISC Design Guide 9
    closed-form results for a sharp-cornered channel (centreline dimensions)."""
    from sectionproperties.analysis.section import Section
    from sectionproperties.pre.library.steel_sections import channel_section

    d, b, tf, tw = 300.0, 90.0, 6.0, 6.0
    geom = channel_section(d=d, b=b, t_f=tf, t_w=tw, r=0, n_r=1)
    geom.create_mesh(mesh_sizes=[tw * tw / 2])
    s = Section(geometry=geom)
    s.calculate_geometric_properties()
    s.calculate_warping_properties()
    h, bb = d - tf, b - tw / 2
    cw = tf * bb**3 * h**2 / 12 * (3 * bb * tf + 2 * h * tw) / (6 * bb * tf + h * tw)
    e0 = 3 * bb**2 * tf / (6 * bb * tf + h * tw)  # shear centre to web centreline
    assert s.get_gamma() == pytest.approx(cw, rel=0.03)
    scx, _ = s.get_sc()
    assert tw / 2 - scx == pytest.approx(e0, rel=0.03)


def test_geometry_validation():
    with pytest.raises(ValidationError, match="bend radius"):
        ColdFormedSection(kind="cf_lipped_c", id="x", D=200, B=10, lip=20, t=2, R=4)
    with pytest.raises(ValidationError, match="half the depth"):
        ColdFormedSection(kind="cf_lipped_c", id="x", D=100, B=60, lip=55, t=2, R=3)
