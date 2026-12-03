"""Loaded and analysable projects for the report tests: the drawing sample
building (or a single frame) with dead, roof live and low-rise wind cases and
the ASCE 7-22 combinations."""

from __future__ import annotations

from drawing_fixtures import PARAMS, sample_project

from steel_engine.io.schema import ProjectFile
from steel_engine.loads.combinations import CombinationOptions, generate
from steel_engine.loads.gravity import area_load_case, roof_live_case
from steel_engine.loads.wind_low_rise import WindLowRiseInput, low_rise_wind_cases
from steel_engine.model.loads import LoadCase, LoadType
from steel_engine.model.templates import frame_building


def loaded_project(single_frame: bool = False, wind: bool = True) -> ProjectFile:
    doc = sample_project()
    m = doc.model
    if single_frame:
        p = PARAMS.model_copy(update={"single_frame": True, "bracing_bays": []})
        g = frame_building(p)
        m.plane = "XZ"
        m.nodes, m.members, m.supports = g.nodes, g.members, g.supports
        m.template = None
    single = 6000.0 if single_frame else None
    dead = area_load_case("D", LoadType.DEAD, 0.25, m.nodes, m.members, projected=False,
                          name="Cladding and purlins", single_width=single)  # fmt: skip
    dead = dead.model_copy(update={"self_weight": True})
    live = roof_live_case("Lr", m.nodes, m.members, reduce=True, single_width=single)
    cases: list[LoadCase] = [dead, live]
    if wind:
        inp = WindLowRiseInput(
            v_mps=45.0, exposure="C", enclosure="enclosed",
            single_width=single, building_length=36000.0 if single_frame else None,
        )  # fmt: skip
        cases += low_rise_wind_cases(m.nodes, m.members, inp)[:4]
    m.load_cases = cases
    m.combinations = generate(cases, CombinationOptions(asd=False))
    return doc
