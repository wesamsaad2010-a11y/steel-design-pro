"""European hot-rolled sections from the ArcelorMittal "Sections and Merchant
Bars" catalogue (dimensions to EN 10365:2017).

``tools/import_arcelormittal.py`` copies the published values unchanged into
``data/sections/en_sections.csv`` (catalogue units: mm, cm^2, cm^3, cm^4, cm^6)
with a manifest holding the source file's SHA-256. This module converts to mm.

Axis naming: the catalogue's y-y (major) and z-z (minor) axes map to this
engine's x-x and y-y.
"""

from __future__ import annotations

import csv
import json
from functools import lru_cache
from pathlib import Path

from steel_engine.sections.properties import SectionProperties

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "sections"
CSV_PATH = DATA_DIR / "en_sections.csv"
MANIFEST_PATH = DATA_DIR / "en_sections.manifest.json"

COLUMNS = (
    "family",
    "designation",
    "G",
    "h",
    "b",
    "tw",
    "tf",
    "r",
    "A",
    "Iy",
    "Wel_y",
    "Wpl_y",
    "iy",
    "Iz",
    "Wel_z",
    "Wpl_z",
    "iz",
    "It",
    "Iw",
    "ys",
    "ym",
)
FAMILIES = ("IPE", "HE", "HL", "HD", "HP_EN", "UB", "UC", "UPE", "UPN", "PFC")


def available() -> bool:
    return CSV_PATH.exists() and MANIFEST_PATH.exists()


def manifest() -> dict[str, object]:
    if not available():
        raise FileNotFoundError("European section catalogue has not been imported")
    data: dict[str, object] = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return data


def database_name() -> str:
    return str(manifest()["database"])


def _f(row: dict[str, str], key: str) -> float | None:
    raw = (row.get(key) or "").strip()
    return None if raw in ("", "-", "–") else float(raw)


def _req(row: dict[str, str], key: str) -> float:
    v = _f(row, key)
    if v is None:
        raise ValueError(f"{row['designation']}: missing {key}")
    return v


def _props(row: dict[str, str], source: str) -> SectionProperties:
    cm = 10.0
    ym = _f(row, "ym")
    return SectionProperties(
        designation=row["designation"],
        shape_type=row["family"],
        source=source,
        validated=True,
        A=_req(row, "A") * cm**2,
        d=_req(row, "h"),
        bf=_req(row, "b"),
        tw=_req(row, "tw"),
        tf=_req(row, "tf"),
        h=_req(row, "h") - 2 * _req(row, "tf") - 2 * _req(row, "r"),
        Ix=_req(row, "Iy") * cm**4,
        Iy=_req(row, "Iz") * cm**4,
        Sx=_req(row, "Wel_y") * cm**3,
        Sy=_req(row, "Wel_z") * cm**3,
        Zx=_req(row, "Wpl_y") * cm**3,
        Zy=_req(row, "Wpl_z") * cm**3,
        # The catalogue rounds iy/iz to 0.1 cm; sqrt(I/A) from the published I
        # and A is exact by definition and avoids up to ~1.5 % rounding error.
        rx=(_req(row, "Iy") / _req(row, "A")) ** 0.5 * cm,
        ry=(_req(row, "Iz") / _req(row, "A")) ** 0.5 * cm,
        J=_req(row, "It") * cm**4,
        Cw=_req(row, "Iw") * cm**6,
        weight_per_m=_req(row, "G"),
        # Channels: the catalogue's ym is the centroid-to-shear-centre distance;
        # the shear centre lies behind the web, i.e. away from the flange toes.
        x0=None if ym is None else -ym * cm,
    )


def clear_cache() -> None:
    _load.cache_clear()


@lru_cache(maxsize=1)
def _load() -> dict[str, SectionProperties]:
    source = database_name()
    out: dict[str, SectionProperties] = {}
    with CSV_PATH.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            p = _props(row, source)
            out[_key(p.designation)] = p
    return out


def _key(designation: str) -> str:
    return " ".join(designation.upper().split())


def get(designation: str) -> SectionProperties | None:
    return _load().get(_key(designation))


def search(family: str | None = None, query: str = "", limit: int = 200) -> list[SectionProperties]:
    q = _key(query)
    out = []
    for p in _load().values():
        if (family and p.shape_type != family) or (q and q not in _key(p.designation)):
            continue
        out.append(p)
        if len(out) >= limit:
            break
    return out
