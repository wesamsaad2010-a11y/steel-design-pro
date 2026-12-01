"""ASCE 7-22 load combinations (Sections 2.3.1, 2.3.6, 2.4.1, 2.4.5)."""

import pytest

from steel_engine.loads.combinations import CombinationError, CombinationOptions, generate
from steel_engine.model.loads import LoadCase, LoadType


def case(cid: str, t: LoadType) -> LoadCase:
    return LoadCase(id=cid, type=t)


PEMB = [
    case("D", LoadType.DEAD),
    case("Coll", LoadType.DEAD),
    case("Lr", LoadType.ROOF_LIVE),
    case("W1", LoadType.WIND),
    case("W2", LoadType.WIND),
]


def factors(combos, method):
    return [c.factors for c in combos if c.method == method]


def test_lrfd_pemb_roof():
    lrfd = factors(generate(PEMB, CombinationOptions(asd=False)), "LRFD")
    assert {"D": 1.4, "Coll": 1.4} in lrfd
    assert {"D": 1.2, "Coll": 1.2, "Lr": 0.5} in lrfd  # 2.3.1(2), no L
    assert {"D": 1.2, "Coll": 1.2, "Lr": 1.6} in lrfd  # 2.3.1(3), L = 0
    assert {"D": 1.2, "Coll": 1.2, "Lr": 1.6, "W1": 0.5} in lrfd
    assert {"D": 1.2, "Coll": 1.2, "W2": 1.0, "Lr": 0.5} in lrfd  # 2.3.1(4)
    assert {"D": 0.9, "Coll": 0.9, "W1": 1.0} in lrfd  # 2.3.1(5)
    assert len(lrfd) == 9
    assert all(c.method == "LRFD" for c in generate(PEMB, CombinationOptions(asd=False)))


def test_asd_pemb_roof():
    asd = factors(generate(PEMB, CombinationOptions(lrfd=False)), "ASD")
    assert {"D": 1.0, "Coll": 1.0} in asd
    assert {"D": 1.0, "Coll": 1.0, "Lr": 1.0} in asd
    assert {"D": 1.0, "Coll": 1.0, "W1": 0.6} in asd
    assert {"D": 1.0, "Coll": 1.0, "W1": 0.45, "Lr": 0.75} in asd  # 2.4.1(6)
    assert {"D": 0.6, "Coll": 0.6, "W2": 0.6} in asd


def test_live_load_reduction_option_and_floor_live():
    cases = [case("D", LoadType.DEAD), case("L", LoadType.LIVE), case("W", LoadType.WIND)]
    full = factors(generate(cases, CombinationOptions(asd=False)), "LRFD")
    assert {"D": 1.2, "L": 1.6} in full
    assert {"D": 1.2, "W": 1.0, "L": 1.0} in full
    reduced = factors(
        generate(cases, CombinationOptions(asd=False, live_factor_reduced=True)), "LRFD"
    )
    assert {"D": 1.2, "W": 1.0, "L": 0.5} in reduced
    assert {"D": 1.2, "L": 1.6} in reduced  # combination 2 is never reduced


def test_seismic_with_ev_and_rho():
    cases = [case("D", LoadType.DEAD), case("L", LoadType.LIVE), case("EX", LoadType.SEISMIC)]
    combos = generate(cases, CombinationOptions(sds=1.0, rho=1.3))
    lrfd = factors(combos, "LRFD")
    asd = factors(combos, "ASD")
    # 1.2D + Ev + Eh + L with Ev = 0.2 SDS D
    assert {"D": pytest.approx(1.4), "EX": 1.3, "L": 1.0} in lrfd
    assert {"D": pytest.approx(1.4), "EX": -1.3, "L": 1.0} in lrfd
    # 0.9D - Ev + Eh
    assert {"D": pytest.approx(0.7), "EX": 1.3} in lrfd
    # D + 0.7Ev + 0.7Eh ; 0.6D - 0.7Ev + 0.7Eh
    assert {"D": pytest.approx(1.14), "EX": pytest.approx(0.91)} in asd
    assert {"D": pytest.approx(0.46), "EX": pytest.approx(-0.91)} in asd
    assert {"D": pytest.approx(1.105), "EX": pytest.approx(0.6825), "L": 0.75} in asd


def test_refusals_and_status():
    with pytest.raises(CombinationError, match="dead"):
        generate([case("L", LoadType.LIVE)], CombinationOptions())
    with pytest.raises(CombinationError, match="SDS"):
        generate([case("D", LoadType.DEAD), case("E", LoadType.SEISMIC)], CombinationOptions())
    with pytest.raises(CombinationError, match="Snow"):
        generate([case("D", LoadType.DEAD), case("S", LoadType.SNOW)], CombinationOptions())
    combos = generate(PEMB, CombinationOptions())
    assert all(c.status == "NOT_VALIDATED" for c in combos)
    assert [c.id for c in combos if c.method == "ASD"][:3] == ["A1", "A2", "A3"]
    assert len({c.id for c in combos}) == len(combos)
    assert all(c.clause.startswith("ASCE 7-22 2.") for c in combos)
