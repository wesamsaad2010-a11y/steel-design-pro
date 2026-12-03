"""Phase 8 report endpoint."""

from steel_engine.io.schema import ModelData, ProjectFile, ProjectInfo
from steel_engine.materials import material_by_id
from steel_engine.model.elements import BuiltUpISection
from steel_engine.model.templates import FrameBuildingParams, frame_building


def _document(name: str = "Jeddah Shed") -> dict:
    g = frame_building(
        FrameBuildingParams(width=20000, length=24000, bays=4, eave_height=6000,
                            ridge_height=7000, bracing_bays=[1], column_section="C",
                            rafter_section="C", brace_section="C", strut_section="C")
    )  # fmt: skip
    doc = ProjectFile(
        project=ProjectInfo(name=name, revision="C"),
        model=ModelData(
            materials=[material_by_id("A992")],
            sections=[
                BuiltUpISection(id="C", d=300, bf_top=200, tf_top=12, bf_bot=200, tf_bot=12, tw=8)
            ],
            nodes=g.nodes,
            members=g.members,
            supports=g.supports,
        ),
    )
    return doc.model_dump(mode="json")


def test_report_pdf(client):
    r = client.post(
        "/api/v1/reports/pdf",
        json={"document": _document(), "include_drawings": False, "date": "2026-12-03"},
    )
    assert r.status_code == 200, r.text
    assert r.headers["content-type"] == "application/pdf"
    assert r.content.startswith(b"%PDF")
    assert 'filename="Jeddah_Shed_RevC_report.pdf"' in r.headers["content-disposition"]
    assert int(r.headers["x-report-pages"]) > 5
    # no load cases: the analysis cannot run and the report says so
    assert r.headers["x-report-status"] == "INCOMPLETE"


def test_report_rejects_invalid_document(client):
    r = client.post("/api/v1/reports/pdf", json={"document": {"project": {}}})
    assert r.status_code == 422
