"""Phase 7 drawing endpoints."""

from steel_engine.io.schema import ModelData, ProjectFile, ProjectInfo
from steel_engine.materials import material_by_id
from steel_engine.model.elements import AiscSection
from steel_engine.model.templates import FrameBuildingParams, frame_building


def _document() -> dict:
    g = frame_building(
        FrameBuildingParams(width=20000, length=24000, bays=4, eave_height=6000,
                            ridge_height=7000, bracing_bays=[1], column_section="C",
                            rafter_section="C", brace_section="C", strut_section="C")
    )  # fmt: skip
    doc = ProjectFile(
        project=ProjectInfo(name="Jeddah Shed"),
        model=ModelData(
            materials=[material_by_id("A992")],
            sections=[AiscSection(id="C", designation="W12X40")],
            nodes=g.nodes,
            members=g.members,
            supports=g.supports,
        ),
    )
    doc.settings.connections = {
        "shear_tab": {"shear": 100e3, "beam_web": 8.0, "support_thickness": 12.0}
    }
    return doc.model_dump(mode="json")


def test_list(client):
    r = client.post("/api/v1/drawings/list", json={"document": _document()})
    assert r.status_code == 200, r.text
    items = {d["number"]: d for d in r.json()}
    assert items["GA-01"]["available"] and items["CD-03"]["available"]
    assert not items["CD-01"]["available"] and "No saved design" in items["CD-01"]["reason"]


def test_render_formats(client):
    doc = _document()
    for fmt, magic in (("pdf", b"%PDF"), ("png", b"\x89PNG"), ("svg", b"<?xml"), ("dxf", b"  0")):
        r = client.post("/api/v1/drawings/render",
                        json={"document": doc, "number": "GA-02", "format": fmt, "dpi": 60})  # fmt: skip
        assert r.status_code == 200, r.text
        assert r.content.startswith(magic), fmt
        assert r.headers["x-sheet-count"] == "1"
        assert f'Jeddah_Shed_GA-02.{fmt}"' in r.headers["content-disposition"]
    full = client.post("/api/v1/drawings/render", json={"document": doc, "number": "ALL"})
    assert full.status_code == 200 and full.headers["x-sheet-count"] == "6"


def test_render_errors(client):
    doc = _document()
    r = client.post("/api/v1/drawings/render", json={"document": doc, "number": "CD-01"})
    assert r.status_code == 422 and "not available" in r.json()["detail"]
    r = client.post("/api/v1/drawings/render",
                    json={"document": doc, "number": "GA-05", "format": "png", "sheet": 3})  # fmt: skip
    assert r.status_code == 422 and "sheet" in r.json()["detail"]
    r = client.post("/api/v1/drawings/render", json={"document": {"bad": 1}, "number": "GA-01"})
    assert r.status_code == 422
