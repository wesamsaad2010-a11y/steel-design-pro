"""Resolve a project section definition to its properties."""

from __future__ import annotations

from steel_engine.model.elements import (
    AiscSection,
    BuiltUpISection,
    ColdFormedSection,
    EuropeanSection,
)
from steel_engine.sections import aisc, european
from steel_engine.sections.built_up import built_up_i_properties
from steel_engine.sections.properties import SectionProperties


class SectionNotFound(LookupError):
    pass


def resolve(
    section: AiscSection | EuropeanSection | BuiltUpISection | ColdFormedSection,
) -> SectionProperties:
    if isinstance(section, ColdFormedSection):
        from steel_engine.sections.cold_formed import cold_formed_properties

        return cold_formed_properties(section)
    if isinstance(section, BuiltUpISection):
        return built_up_i_properties(section)
    if isinstance(section, EuropeanSection):
        if not section.database.startswith("ArcelorMittal") or not european.available():
            raise SectionNotFound(f"Section database {section.database!r} is not available")
        en = european.get(section.designation)
        if en is None:
            raise SectionNotFound(f"{section.designation} is not in {european.database_name()}")
        return en
    if section.database != aisc.DATABASE_NAME:
        raise SectionNotFound(f"Unsupported section database {section.database!r}")
    props = aisc.get(section.designation)
    if props is None:
        raise SectionNotFound(f"{section.designation} is not in {aisc.DATABASE_NAME}")
    return props
