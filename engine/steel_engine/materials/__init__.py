"""Standard structural steel materials.

Fy and Fu are the specified minimum values of the ASTM specifications as
listed in AISC Steel Construction Manual (16th Ed.) Table 2-4, converted
exactly from ksi to MPa. E = 29,000 ksi and G = 11,200 ksi as defined in
AISC 360-22 (Symbols / Section B1 references). Density 490 lb/ft^3.

STATUS: values entered from the cited sources; each is checked by a unit test
against the ksi values. Engineers must confirm the grade for the project.
"""

from __future__ import annotations

from steel_engine.core.units import ksi_to_mpa
from steel_engine.model.elements import Material

_E = ksi_to_mpa(29000.0)
_G = ksi_to_mpa(11200.0)
# 490 lb/ft^3 -> kg/m^3: 1 lb = 0.45359237 kg, 1 ft = 0.3048 m (exact)
_DENSITY = 490 * 0.45359237 / 0.3048**3

_SOURCE = "ASTM minimums per AISC Manual 16th Ed. Table 2-4; E, G per AISC 360-22"


def _steel(id_: str, name: str, standard: str, fy_ksi: float, fu_ksi: float) -> Material:
    return _mpa(id_, name, standard, ksi_to_mpa(fy_ksi), ksi_to_mpa(fu_ksi), _SOURCE)


def _mpa(id_: str, name: str, standard: str, fy: float, fu: float, source: str) -> Material:
    return Material(
        id=id_,
        name=name,
        standard=standard,
        Fy=fy,
        Fu=fu,
        E=_E,
        G=_G,
        nu=0.3,
        density=_DENSITY,
        source=source,
    )


STANDARD_MATERIALS: tuple[Material, ...] = (
    _steel("A992", "ASTM A992 (W shapes)", "ASTM A992/A992M", 50, 65),
    _steel("A36", "ASTM A36", "ASTM A36/A36M", 36, 58),
    _steel("A572-50", "ASTM A572 Grade 50", "ASTM A572/A572M Gr. 50", 50, 65),
    _steel("A500C-RECT", "ASTM A500 Grade C (rectangular HSS)", "ASTM A500/A500M Gr. C", 50, 62),
    _steel("A500C-ROUND", "ASTM A500 Grade C (round HSS)", "ASTM A500/A500M Gr. C", 46, 62),
    _steel("A1085", "ASTM A1085 Grade A (HSS)", "ASTM A1085/A1085M Gr. A", 50, 65),
    _steel("A53B", "ASTM A53 Grade B (pipe)", "ASTM A53/A53M Gr. B", 35, 60),
)


_EN_SOURCE = (
    "EN 10025-2:2019 Table 7: minimum ReH for nominal thickness <= 16 mm and minimum Rm "
    "for 3 mm <= t <= 100 mm; E, G per AISC 360-22. ReH falls for thicker elements and "
    "is not reduced automatically."
)

# European hot-rolled structural steels, used with AISC 360 design: Fy = ReH, Fu = Rm(min).
EN_MATERIALS: tuple[Material, ...] = (
    _mpa("S235", "EN 10025-2 S235 (t <= 16 mm)", "EN 10025-2 S235JR/J0/J2", 235, 360, _EN_SOURCE),
    _mpa("S275", "EN 10025-2 S275 (t <= 16 mm)", "EN 10025-2 S275JR/J0/J2", 275, 410, _EN_SOURCE),
    _mpa(
        "S355", "EN 10025-2 S355 (t <= 16 mm)", "EN 10025-2 S355JR/J0/J2/K2", 355, 470, _EN_SOURCE
    ),
)


def material_by_id(material_id: str) -> Material | None:
    return next((m for m in ALL_MATERIALS if m.id == material_id), None)


# Cold-formed sheet steels (purlins, girts). Specified minimums per the ASTM
# specifications (steels listed as applicable in AISI S100-16, Section A2).
COLD_FORMED_MATERIALS: tuple[Material, ...] = (
    _steel(
        "A1011-SS50",
        "ASTM A1011 SS Grade 50 (hot-rolled sheet)",
        "ASTM A1011/A1011M SS Gr. 50",
        50,
        65,
    ),
    _steel(
        "A653-SS50-1",
        "ASTM A653 SS Grade 50 Class 1 (galvanized)",
        "ASTM A653/A653M SS Gr. 50 Cl. 1",
        50,
        65,
    ),
)
ALL_MATERIALS: tuple[Material, ...] = STANDARD_MATERIALS + EN_MATERIALS + COLD_FORMED_MATERIALS
