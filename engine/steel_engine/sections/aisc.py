"""AISC Shapes Database v16.0 loader.

The database file itself is not typed by hand: ``tools/import_aisc_shapes.py``
converts the official AISC Excel file into
``steel_engine/data/sections/aisc_shapes_v16_0.csv`` (U.S. customary columns,
unchanged values) and writes a manifest with the SHA-256 of the source file.
This module converts to mm units exactly (1 in = 25.4 mm).
"""

from __future__ import annotations

import csv
import json
from functools import lru_cache
from pathlib import Path

from steel_engine.sections.properties import SectionProperties

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "sections"
CSV_PATH = DATA_DIR / "aisc_shapes_v16_0.csv"
MANIFEST_PATH = DATA_DIR / "aisc_shapes_v16_0.manifest.json"
DATABASE_NAME = "AISC Shapes Database v16.0"

# Columns kept from the AISC file (U.S. customary units).
COLUMNS = (
    "Type",
    "EDI_Std_Nomenclature",
    "AISC_Manual_Label",
    "W",
    "A",
    "d",
    "bf",
    "tw",
    "tf",
    "B",
    "Ht",
    "t",
    "tdes",
    "OD",
    "Ix",
    "Zx",
    "Sx",
    "rx",
    "Iy",
    "Zy",
    "Sy",
    "ry",
    "J",
    "Cw",
    "h/tw",
    "kdes",
)

SUPPORTED_TYPES = ("W", "S", "M", "HP", "C", "MC", "L", "HSS", "PIPE")

_IN = 25.4
_LB_PER_FT_TO_KG_PER_M = 0.45359237 / 0.3048


class SectionDatabaseMissing(RuntimeError):
    pass


def available() -> bool:
    return CSV_PATH.exists() and MANIFEST_PATH.exists()


def manifest() -> dict[str, object]:
    if not available():
        raise SectionDatabaseMissing(
            f"{DATABASE_NAME} has not been imported. Run tools/import_aisc_shapes.py "
            "with the official AISC Excel file."
        )
    data: dict[str, object] = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return data


def _num(row: dict[str, str], key: str) -> float | None:
    raw = (row.get(key) or "").strip()
    if raw in ("", "–", "-", "—"):
        return None
    return float(raw)


def _req(row: dict[str, str], key: str) -> float:
    value = _num(row, key)
    if value is None:
        raise ValueError(f"{row.get('AISC_Manual_Label')}: missing {key}")
    return value


def _shape_family(row: dict[str, str]) -> str:
    t = row["Type"].strip()
    if t == "HSS":
        return "HSS_ROUND" if _num(row, "OD") is not None else "HSS_RECT"
    return t


def _to_props(row: dict[str, str]) -> SectionProperties:
    def L(v: float | None) -> float | None:
        return None if v is None else v * _IN

    w = _num(row, "W")
    cw = _num(row, "Cw")
    family = _shape_family(row)
    tw = _num(row, "tw")
    h_tw = _num(row, "h/tw")
    kdes = _num(row, "kdes")
    d = _num(row, "d")
    # Web clear height h for slenderness (AISC Table B4.1): from the tabulated
    # h/tw when present, else d - 2 kdes. Files imported before Phase 5 have
    # neither; design then uses d - 2 tf (larger h, conservative).
    if family in ("W", "S", "M", "HP", "C", "MC") and tw is not None:
        h = h_tw * tw if h_tw is not None else (d - 2 * kdes if d and kdes else None)
    else:
        h = None
    thickness = (
        _num(row, "tf") if family not in ("HSS_RECT", "HSS_ROUND", "PIPE") else _num(row, "tdes")
    )
    return SectionProperties(
        designation=row["AISC_Manual_Label"].strip(),
        shape_type=family,
        source=DATABASE_NAME,
        validated=True,
        A=_req(row, "A") * _IN**2,
        d=L(_num(row, "d") or _num(row, "Ht") or _num(row, "OD")),
        bf=L(_num(row, "bf") or _num(row, "B") or _num(row, "OD")),
        tw=L(_num(row, "tw") or _num(row, "tdes")),
        tf=L(thickness),
        Ix=_req(row, "Ix") * _IN**4,
        Iy=_req(row, "Iy") * _IN**4,
        Sx=_req(row, "Sx") * _IN**3,
        Sy=_req(row, "Sy") * _IN**3,
        Zx=_req(row, "Zx") * _IN**3,
        Zy=_req(row, "Zy") * _IN**3,
        rx=_req(row, "rx") * _IN,
        ry=_req(row, "ry") * _IN,
        J=_req(row, "J") * _IN**4,
        Cw=None if cw is None else cw * _IN**6,
        h=L(h),
        weight_per_m=None if w is None else w * _LB_PER_FT_TO_KG_PER_M,
    )


@lru_cache(maxsize=1)
def _load() -> dict[str, SectionProperties]:
    manifest()  # raises if missing
    shapes: dict[str, SectionProperties] = {}
    with CSV_PATH.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            if row["Type"].strip() not in SUPPORTED_TYPES:
                continue
            try:
                props = _to_props(row)
            except ValueError:
                continue  # incomplete rows (e.g. some double angles) are not offered
            shapes[props.designation.upper()] = props
    return shapes


def get(designation: str) -> SectionProperties | None:
    return _load().get(designation.strip().upper())


def search(
    shape_type: str | None = None, query: str = "", limit: int = 200
) -> list[SectionProperties]:
    q = query.strip().upper()
    out = []
    for p in _load().values():
        if shape_type and p.shape_type != shape_type:
            continue
        if q and q not in p.designation.upper():
            continue
        out.append(p)
        if len(out) >= limit:
            break
    return out


def clear_cache() -> None:
    _load.cache_clear()
