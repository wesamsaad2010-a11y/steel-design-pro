"""Sample project for the drawing tests: a two-span gable building with
bracing, purlins, girts and the four connection designs saved."""

from __future__ import annotations

from steel_engine.io.schema import ModelData, ProjectFile, ProjectInfo, TemplateRecord
from steel_engine.materials import material_by_id
from steel_engine.model.elements import BuiltUpISection
from steel_engine.model.templates import FrameBuildingParams, frame_building

IN = 25.4

PARAMS = FrameBuildingParams(
    width=24000, length=36000, bays=6, spans=[12000, 12000], eave_height=7000,
    ridge_height=8200, bracing_bays=[1, 6], column_section="W12", rafter_section="W16",
    brace_section="ROD", strut_section="W8",
)  # fmt: skip

# welded sections: no licensed section database is needed by the tests
SECTIONS = [
    BuiltUpISection(id="W12", name="WI 300x200", d=300, bf_top=200, tf_top=12, bf_bot=200,
                    tf_bot=12, tw=8),
    BuiltUpISection(id="W16", name="WI 400x150", d=400, bf_top=150, tf_top=10, bf_bot=150,
                    tf_bot=10, tw=6),
    BuiltUpISection(id="W8", name="WI 200x100", d=200, bf_top=100, tf_top=6, bf_bot=100,
                    tf_bot=6, tw=5),
    BuiltUpISection(id="ROD", name="WI 100x100", d=100, bf_top=100, tf_top=6, bf_bot=100,
                    tf_bot=6, tw=6),
]  # fmt: skip

CF = {"kind": "cf_lipped_c", "id": "P1", "D": 200, "B": 75, "lip": 20, "t": 2.0, "R": 3}

CONNECTIONS = {
    "base_plate": {
        "compression": 500e3, "tension": 0.0, "shear": 20e3, "plate_b": 300,
        "plate_n": 400, "plate_thickness": 25, "pedestal_b": 500, "pedestal_n": 600,
    },
    "end_plate": {
        "beam_depth": 20.8 * IN, "beam_flange_width": 8.22 * IN,
        "beam_flange_thickness": 0.522 * IN, "beam_web": 0.375 * IN, "beam_material": "A992",
        "plate_width": 9 * IN, "plate_material": "A572-50", "gauge": 5.5 * IN,
        "pf_outer": 2 * IN, "pf_inner": 2 * IN, "edge": 1.625 * IN, "web_weld": 8,
        "shear": 178e3, "column_depth": 14.3 * IN, "column_flange_width": 14.6 * IN,
        "column_flange_thickness": 0.86 * IN, "column_web": 0.525 * IN,
        "column_k": 1.46 * IN, "column_material": "A992", "moment": 450e6,
        "plate_thickness": 0.875 * IN, "bolt": '1"', "bolt_group": "120",
    },
    "shear_tab": {"shear": 100e3, "beam_web": 8.0, "support_thickness": 12.0},
    "gusset": {
        "tension": 300e3, "compression": 200e3, "brace_thickness": 10.0,
        "weld_length": 250.0, "support_thickness": 16.0,
    },
}  # fmt: skip


def sample_project(connections: bool = True, purlins: bool = True) -> ProjectFile:
    g = frame_building(PARAMS)
    a992 = material_by_id("A992")
    assert a992 is not None
    model = ModelData(
        plane=g.plane,
        template=TemplateRecord(name="frame_building", params=PARAMS.model_dump()),
        materials=[a992],
        sections=SECTIONS,
        nodes=g.nodes,
        members=g.members,
        supports=g.supports,
    )
    doc = ProjectFile(
        project=ProjectInfo(name="Riyadh Warehouse", client="Client Co.", location="Riyadh",
                            engineer="A. Saad", revision="B"),
        model=model,
    )  # fmt: skip
    if purlins:
        doc.settings.purlins = {
            "roof": {"section": CF, "span": 6000, "spacing": 1500},
            "wall": {"section": CF, "span": 6000, "spacing": 1800, "member": "girt"},
        }
    if connections:
        doc.settings.connections = CONNECTIONS
    return doc
