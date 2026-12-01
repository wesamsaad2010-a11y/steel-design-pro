import pytest

from steel_engine.core.units import mpa_to_ksi
from steel_engine.materials import STANDARD_MATERIALS, material_by_id

# (Fy ksi, Fu ksi) per ASTM specified minimums (AISC Manual 16th Ed. Table 2-4)
EXPECTED = {
    "A992": (50, 65),
    "A36": (36, 58),
    "A572-50": (50, 65),
    "A500C-RECT": (50, 62),
    "A500C-ROUND": (46, 62),
    "A1085": (50, 65),
    "A53B": (35, 60),
}


@pytest.mark.parametrize("mid, values", EXPECTED.items())
def test_specified_minimums(mid, values):
    m = material_by_id(mid)
    assert m is not None
    assert mpa_to_ksi(m.Fy) == pytest.approx(values[0], rel=1e-12)
    assert mpa_to_ksi(m.Fu) == pytest.approx(values[1], rel=1e-12)


def test_elastic_constants_and_density():
    for m in STANDARD_MATERIALS:
        assert mpa_to_ksi(m.E) == pytest.approx(29000, rel=1e-12)
        assert mpa_to_ksi(m.G) == pytest.approx(11200, rel=1e-12)
        assert m.E == pytest.approx(199_948, abs=1)  # ~200 000 MPa
        assert m.density == pytest.approx(7849.05, abs=0.01)  # 490 lb/ft^3
        assert m.source


def test_custom_material_validation():
    from pydantic import ValidationError

    from steel_engine.model.elements import Material

    with pytest.raises(ValidationError, match="Fu"):
        Material(id="X", name="bad", Fy=400, Fu=300, E=200000, G=77000, nu=0.3, density=7850)
    with pytest.raises(ValidationError):
        Material(id="X", name="bad", Fy=-1, Fu=300, E=200000, G=77000, nu=0.3, density=7850)


# EN 10025-2:2019 Table 7: ReH for t <= 16 mm, Rm minimum for 3 <= t <= 100 mm (MPa)
@pytest.mark.parametrize(
    "mid, fy, fu", [("S235", 235, 360), ("S275", 275, 410), ("S355", 355, 470)]
)
def test_en_10025_grades(mid, fy, fu):
    m = material_by_id(mid)
    assert m is not None
    assert (m.Fy, m.Fu) == (fy, fu)
    assert "16 mm" in m.source and "not reduced automatically" in m.source
