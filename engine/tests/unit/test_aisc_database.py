"""Checks on the imported AISC Shapes Database v16.0.

Skipped when the database has not been imported (it is licensed data and is
not stored in the repository). Spot values below are cross-checks against the
AISC Steel Construction Manual, 16th Ed., Part 1 tables.
"""

import pytest

from steel_engine.sections import aisc

pytestmark = pytest.mark.skipif(not aisc.available(), reason="AISC database not imported")

IN = 25.4


def test_manifest_records_source():
    m = aisc.manifest()
    assert m["database"] == "AISC Shapes Database v16.0"
    assert len(str(m["source_sha256"])) == 64
    assert m["sheet"] == "Database v16.0"


def test_families_present():
    for family in ("W", "S", "M", "HP", "C", "MC", "L", "HSS_RECT", "HSS_ROUND", "PIPE"):
        assert aisc.search(family, limit=1), family


@pytest.mark.parametrize(
    "label, A, Ix, Sx, Zx, ry, J, Cw",
    [
        # Manual Table 1-1
        ("W18X35", 10.3, 510, 57.6, 66.5, 1.22, 0.506, 1140),
        ("W14X90", 26.5, 999, 143, 157, 3.70, 4.06, 16000),
    ],
)
def test_w_shape_cross_check(label, A, Ix, Sx, Zx, ry, J, Cw):
    p = aisc.get(label)
    assert p is not None
    assert p.A == pytest.approx(A * IN**2)
    assert p.Ix == pytest.approx(Ix * IN**4)
    assert p.Sx == pytest.approx(Sx * IN**3)
    assert p.Zx == pytest.approx(Zx * IN**3)
    assert p.ry == pytest.approx(ry * IN)
    assert p.J == pytest.approx(J * IN**4)
    assert p.Cw == pytest.approx(Cw * IN**6)


def test_lookup_is_case_insensitive_and_search_filters():
    assert aisc.get("w18x35") is not None
    hits = aisc.search("W", "W18X")
    assert hits and all(h.designation.startswith("W18X") for h in hits)
    assert aisc.get("W99X999") is None


def test_every_shape_has_positive_properties():
    for p in aisc.search(limit=10_000):
        assert p.A > 0 and p.Ix > 0 and p.Iy > 0 and p.Sx > 0 and p.Zx > 0, p.designation
        assert p.rx == pytest.approx((p.Ix / p.A) ** 0.5, rel=0.02), p.designation
