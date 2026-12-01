"""Checks on the imported ArcelorMittal European section catalogue.

Skipped when the catalogue has not been imported (licensed data, not stored in
the repository). Values are checked two independent ways:

* against commonly published EN 10365 table values (IPE 300, HE 300 B), and
* against a finite-element model of the same geometry (sectionproperties),
  which tests the import, unit conversion and axis mapping end to end.
"""

import pytest

from steel_engine.model.elements import EuropeanSection
from steel_engine.sections import european
from steel_engine.sections.resolve import SectionNotFound, resolve

pytestmark = pytest.mark.skipif(not european.available(), reason="EN catalogue not imported")

CM = 10.0


def test_manifest_records_source():
    m = european.manifest()
    assert str(m["database"]).startswith("ArcelorMittal Sections and Merchant Bars")
    assert len(str(m["source_sha256"])) == 64


def test_families_present():
    for family in european.FAMILIES:
        assert european.search(family, limit=1), family


@pytest.mark.parametrize(
    "designation, A, Iy, Wely, Wply, iz, It, Iw",
    [
        ("IPE 300", 53.81, 8356, 557.1, 628.4, 3.35, 20.12, 125.9e3),
        ("HE 300 B", 149.1, 25170, 1678, 1869, 7.58, 185.0, 1688e3),
    ],
)
def test_published_table_cross_check(designation, A, Iy, Wely, Wply, iz, It, Iw):
    p = european.get(designation)
    assert p is not None
    assert p.A == pytest.approx(A * CM**2, rel=5e-3)
    assert p.Ix == pytest.approx(Iy * CM**4, rel=5e-3)
    assert p.Sx == pytest.approx(Wely * CM**3, rel=5e-3)
    assert p.Zx == pytest.approx(Wply * CM**3, rel=5e-3)
    assert p.ry == pytest.approx(iz * CM, rel=1e-2)
    # Torsion constants differ slightly between catalogue editions (fillet treatment).
    assert p.J == pytest.approx(It * CM**4, rel=3e-2)
    assert p.Cw == pytest.approx(Iw * CM**6, rel=5e-3)


def test_ipe_300_against_finite_elements():
    from sectionproperties.analysis import Section
    from sectionproperties.pre.library import i_section

    p = european.get("ipe   300")  # lookup ignores case and spacing
    assert p is not None
    geom = i_section(d=p.d, b=p.bf, t_f=p.tf, t_w=p.tw, r=15.0, n_r=16)
    geom.create_mesh(mesh_sizes=[4.0])
    s = Section(geom)
    s.calculate_geometric_properties()
    s.calculate_warping_properties()
    ixx, iyy, _ = s.get_ic()
    assert p.A == pytest.approx(s.get_area(), rel=5e-3)
    assert p.Ix == pytest.approx(ixx, rel=5e-3)
    assert p.Iy == pytest.approx(iyy, rel=5e-3)
    assert p.J == pytest.approx(s.get_j(), rel=3e-2)
    assert p.Cw == pytest.approx(s.get_gamma(), rel=2e-2)


def test_channel_shear_centre_against_finite_elements():
    from sectionproperties.analysis import Section
    from sectionproperties.pre.library import channel_section

    p = european.get("UPE 200")
    assert p is not None and p.x0 is not None
    geom = channel_section(d=p.d, b=p.bf, t_f=p.tf, t_w=p.tw, r=13.0, n_r=8)
    geom.create_mesh(mesh_sizes=[5.0])
    s = Section(geom)
    s.calculate_geometric_properties()
    s.calculate_warping_properties()
    cx, _ = s.get_c()
    scx, _ = s.get_sc()
    # Catalogue ym is published to 0.1 cm and differs from the FE value by about
    # 3 % (54 mm vs 52.4 mm), consistent with a thin-walled calculation.
    assert p.x0 == pytest.approx(scx - cx, rel=4e-2)


def test_resolve_european_section():
    props = resolve(EuropeanSection(id="S1", designation="HE 300 B"))
    assert props.source == european.database_name()
    with pytest.raises(SectionNotFound):
        resolve(EuropeanSection(id="S2", designation="IPE 999"))
