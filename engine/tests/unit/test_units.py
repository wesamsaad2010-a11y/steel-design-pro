import math

import pytest

from steel_engine.core import units


def test_exact_definitions():
    assert units.MM_PER_INCH == 25.4
    assert units.N_PER_LBF == pytest.approx(4.4482216152605, rel=1e-15)


def test_ksi_to_mpa_reference_value():
    # 50 ksi is commonly quoted as 344.7 MPa (A992 Fy); check to 0.01 MPa.
    assert units.ksi_to_mpa(50) == pytest.approx(344.738, abs=0.01)


@pytest.mark.parametrize("value", [0.0, 1.0, 12.5, 1e6])
def test_round_trips(value):
    assert math.isclose(units.mm_to_inch(units.inch_to_mm(value)), value, rel_tol=1e-12)
    assert math.isclose(units.n_to_kip(units.kip_to_n(value)), value, rel_tol=1e-12)
    assert math.isclose(units.mpa_to_ksi(units.ksi_to_mpa(value)), value, rel_tol=1e-12)
