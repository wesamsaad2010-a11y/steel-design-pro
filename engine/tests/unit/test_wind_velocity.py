"""ASCE 7-22 Chapter 26 velocity pressure."""

import pytest

from steel_engine.core.units import MM_PER_FOOT, psf_to_kpa
from steel_engine.loads.wind import WindInputError, design_pressure, ke, kz, velocity_pressure

FT = MM_PER_FOOT


@pytest.mark.parametrize(
    "z_ft, exposure, expected",
    [
        # Values of Table 26.10-1 (ASCE 7-22), two decimals
        (15, "B", 0.57),
        (15, "C", 0.85),
        (15, "D", 1.03),
        (0, "C", 0.85),  # below 15 ft uses 15 ft
    ],
)
def test_kz_table_values(z_ft, exposure, expected):
    assert kz(z_ft * FT, exposure) == pytest.approx(expected, abs=0.006)


def test_kz_increases_with_height_and_caps_above_gradient():
    assert kz(30 * FT, "C") > kz(20 * FT, "C")
    assert kz(500 * FT, "C") == pytest.approx(1.74, abs=0.006)  # Table 26.10-1
    assert kz(3000 * FT, "C") == 2.41  # zg < z <= 3,280 ft
    with pytest.raises(WindInputError):
        kz(4000 * FT, "C")


def test_kz_chapter28_exposure_b_footnote():
    assert kz(20 * FT, "B") == pytest.approx(0.62, abs=0.006)
    assert kz(20 * FT, "B", chapter28=True) == 0.70
    assert kz(29 * FT, "B", chapter28=True) == 0.70
    assert kz(40 * FT, "B", chapter28=True) == pytest.approx(0.74, abs=0.006)
    assert kz(20 * FT, "C", chapter28=True) == pytest.approx(0.90, abs=0.006)


def test_ke_sea_level_and_elevation():
    assert ke(0) == 1.0
    assert ke(1000) == pytest.approx(0.8880, abs=5e-4)  # exp(-0.0000362 * 3280.8)


def test_velocity_pressure_formula():
    # V = 115 mph -> 51.4096 m/s; Exposure C at 15 ft: Kz = 2.41 (15/2460)^(2/9.8)
    q = velocity_pressure(15 * FT, 115 * 0.44704, "C")
    k = 2.41 * (15 / 2460) ** (2 / 9.8)
    assert q.v_mph == pytest.approx(115)
    assert q.q_psf == pytest.approx(0.00256 * k * 115**2)
    assert q.q_kpa == pytest.approx(psf_to_kpa(q.q_psf))
    with pytest.raises(WindInputError):
        velocity_pressure(5000, 50, "C", kzt=0.9)


def test_design_pressure_applies_kd():
    assert design_pressure(1.0, 0.8, 0.18) == pytest.approx(0.85 * 0.62)
    assert design_pressure(1.0, -0.69, -0.18) == pytest.approx(0.85 * -0.51)
