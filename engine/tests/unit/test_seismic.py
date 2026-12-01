"""ASCE 7-22 Section 12.8 equivalent lateral force."""

import pytest

from steel_engine.core.units import MM_PER_FOOT
from steel_engine.loads.seismic import SeismicInputError, cu, elf_case, elf_coefficient


def test_cu_interpolation():
    assert cu(0.05) == 1.7
    assert cu(0.15) == 1.6
    assert cu(0.25) == pytest.approx(1.45)
    assert cu(0.6) == 1.4


def base(**kw):
    args = {
        "sds": 0.5,
        "sd1": 0.4,
        "s1": 0.3,
        "tl": 8,
        "r": 3.5,
        "risk_category": "II",
        "hn_mm": 8 * 1000,
        "period_type": "steel_moment_frame",
    }
    args.update(kw)
    return elf_coefficient(**args)


def test_period_and_short_period_plateau():
    res = base()
    hn_ft = 8000 / MM_PER_FOOT
    assert res.ta == pytest.approx(0.028 * hn_ft**0.8)
    assert res.t == pytest.approx(res.ta)  # Section 12.8.2: Ta used directly
    assert res.t_upper == pytest.approx(1.4 * res.ta)  # Cu for SD1 >= 0.4
    assert res.cs == pytest.approx(0.5 / 3.5)  # SDS / (R/Ie)
    assert res.cs_governing == "Eq. 12.8-3"
    assert res.t < 0.5 and res.k == 1.0  # Section 12.8.3


def test_long_period_cap_and_minimums():
    tall = base(hn_mm=30 * 1000, sd1=0.3, sds=0.4)
    assert tall.cs_governing == "Eq. 12.8-4"
    assert tall.cs == pytest.approx(0.3 / (tall.t * 3.5))
    assert 1.0 < tall.k < 2.0
    tiny = base(sds=0.05, sd1=0.01, s1=0.01, hn_mm=60 * 1000)
    assert tiny.cs == pytest.approx(0.01)
    assert tiny.cs_governing == "Eq. 12.8-6"
    near_fault = base(s1=0.8, sds=0.3, sd1=0.6, hn_mm=60 * 1000, r=8)
    assert near_fault.cs == pytest.approx(0.5 * 0.8 / 8)
    assert near_fault.cs_governing == "Eq. 12.8-7"
    rc4 = base(risk_category="IV")
    assert rc4.ie == 1.5 and rc4.cs == pytest.approx(0.5 / (3.5 / 1.5))
    with pytest.raises(SeismicInputError):
        base(sds=0)


def test_force_distribution_sums_to_base_shear():
    res = base()
    case = elf_case(
        "EX", "X", {1: 100e3, 2: 50e3, 3: 50e3}, {1: 0.0, 2: 6000.0, 3: 6000.0}, res, {}
    )
    v = res.cs * 200e3
    assert sum(ld.fx for ld in case.nodal_loads) == pytest.approx(v)
    assert {ld.node for ld in case.nodal_loads} == {2, 3}
    assert case.status == "VALIDATED"
    assert case.generated_by["V_N"] == pytest.approx(v)
