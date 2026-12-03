"""Phase 7: drawing engine, GA drawings, connection details and exports."""

import io
import math
import xml.etree.ElementTree as ET

import ezdxf
import pytest
from drawing_fixtures import sample_project

from steel_engine.drawings import DrawingError, build, build_all, catalogue, ga
from steel_engine.drawings.context import MarkRow, build_context, grid_letter
from steel_engine.drawings.core import Circle, Sheet, Text, fit_view, fmt_length
from steel_engine.drawings.render import bounds, to_dxf, to_pdf, to_png, to_svg
from steel_engine.io.schema import ModelData, ProjectFile, ProjectInfo
from steel_engine.model.elements import MemberRole
from steel_engine.model.templates import FrameBuildingParams, frame_building


def texts(sheet: Sheet) -> list[str]:
    return [e.text for e in sheet.entities if isinstance(e, Text)]


def test_fmt_length_and_grid_letters():
    assert fmt_length(6000.4, "SI") == "6000"
    assert fmt_length(25.4 * 12 * 20 + 25.4 * 3.5, "US") == "20'-3 1/2\""
    assert fmt_length(25.4 * 11.99, "US") == "1'-0\""
    assert [grid_letter(i) for i in (0, 7, 8, 13, 23, 24)] == ["A", "H", "J", "P", "Z", "AA"]


def test_fit_view_uses_the_next_standard_scale():
    vf = fit_view(0, 0, 36000, 24000, (0, 0, 200, 150), margin=0)
    assert vf.scale == 200  # 36000/200 = 180 mm <= 200 mm; 1:150 would need 240 mm
    assert vf.p(18000, 12000) == pytest.approx((100, 75))


def test_catalogue_full_project():
    info = {d.number: d for d in catalogue(sample_project())}
    assert list(info) == [
        "GA-01", "GA-02", "GA-03", "GA-04", "GA-05", "CD-01", "CD-02", "CD-03", "CD-04"
    ]  # fmt: skip
    assert all(d.available for d in info.values())


def test_details_need_saved_designs_and_valid_inputs():
    doc = sample_project(connections=False)
    info = {d.number: d for d in catalogue(doc)}
    assert info["GA-01"].available
    for n in ("CD-01", "CD-02", "CD-03", "CD-04"):
        assert not info[n].available and "No saved design" in info[n].reason
    doc.settings.connections = {"shear_tab": {"shear": 100e3}}  # beam_web missing
    info = {d.number: d for d in catalogue(doc)}
    assert "not valid" in info["CD-03"].reason
    with pytest.raises(DrawingError, match="CD-03 is not available"):
        build(doc, "CD-03")
    with pytest.raises(DrawingError, match="Unknown drawing"):
        build(doc, "XX-99")


def test_empty_and_2d_models():
    empty = ProjectFile(project=ProjectInfo(name="Empty"))
    assert not any(d.available for d in catalogue(empty))
    g = frame_building(
        FrameBuildingParams(width=20000, eave_height=6000, ridge_height=7000, single_frame=True)
    )
    doc = ProjectFile(
        project=ProjectInfo(name="2D"),
        model=ModelData(plane="XZ", nodes=g.nodes, members=g.members, supports=g.supports),
    )
    info = {d.number: d for d in catalogue(doc)}
    assert not info["GA-01"].available and "3D" in info["GA-01"].reason
    assert info["GA-04"].available and info["GA-05"].available
    sheet = build(doc, "GA-04")[0]
    assert "FRAME ELEVATION" in texts(sheet)
    # unassigned sections are reported, not invented
    sched = build(doc, "GA-05")[0]
    assert "NOT ASSIGNED" in texts(sched)
    assert any(t.endswith(" *") for t in texts(sched))


def test_marks_grids_and_weights():
    doc = sample_project()
    ctx = build_context(doc)
    assert ctx.grids.xs == [0, 12000, 24000]
    assert len(ctx.grids.ys) == 7
    rows = {r.mark: r for r in ctx.mark_rows}
    assert len(rows["C1"].members) == 14 and rows["C1"].length == 7000  # outer columns
    assert len(rows["C2"].members) == 7 and rows["C2"].length == 8200  # interior, to the ridge
    assert len(rows["R1"].members) == 14
    assert round(rows["R1"].length) == round(math.hypot(12000, 1200))
    assert all(r.role is MemberRole.BRACE for k, r in rows.items() if k.startswith("BR"))
    assert sum(len(r.members) for r in rows.values()) == len(doc.model.members)
    # weight = A x density x length, independently
    a = 2 * 200 * 12 + (300 - 24) * 8  # welded I, no fillets
    assert ctx.props["W12"].A == pytest.approx(a)
    assert ctx.mass_per_m("W12", "A992") == pytest.approx(a * 1e-6 * 7850, rel=1e-3)


def test_ga_sheets_content():
    doc = sample_project()
    s1 = build(doc, "GA-01", "2026-12-03")[0]
    t = texts(s1)
    assert "GA-01" in t and "RIYADH WAREHOUSE" not in t and "Riyadh Warehouse" in t
    assert s1.scales == ["1:200"] and "1:200" in t
    assert {"A", "B", "C", "1", "7"} <= set(t)
    assert "36000" in t and "24000" in t and "6000" in t and "12000" in t
    assert t.count("BP1") == 21 and t.count("C1") == 14
    assert "not for construction" in " ".join(t)
    s2 = build(doc, "GA-02")[0]
    t2 = texts(s2)
    assert "PU" in t2 and any("C200x75x20x2 at 1500" in x for x in t2)
    purlins = [e for e in s2.entities if getattr(e, "layer", "") == "S-PURLIN"]
    # 12060 mm rafter, 1500 spacing: 7 lines per rafter (k*s <= L - 0.3s), two rafters
    assert len(purlins) == 14
    s3 = build(doc, "GA-03")[0]
    assert {"SIDE WALL ELEVATION ON GRID A", "SIDE WALL ELEVATION ON GRID C"} <= set(texts(s3))
    s4 = build(doc, "GA-04")[0]
    t4 = texts(s4)
    assert "FRAME ON GRID 1" in t4 and any(x.startswith("SLOPE 5.71°") for x in t4)
    assert any("grids 1, 2, 3, 4, 5, 6, 7" in x for x in t4)
    assert any(x.startswith("EAVE +7.000") for x in t4)


def test_schedule_runs_onto_continuation_sheets():
    ctx = build_context(sample_project())
    base = ctx.mark_rows[0]
    ctx.mark_rows = [
        MarkRow(f"M{i}", base.role, base.section, base.material, 1000.0 + i, [1]) for i in range(80)
    ]
    sheets = ga.schedules(ctx)
    assert [s.number for s in sheets][:2] == ["GA-05", "GA-05.2"]
    assert any("(continued)" in x for s in sheets[1:] for x in texts(s))


def test_details_geometry_from_the_design():
    doc = sample_project()
    ep = build(doc, "CD-02")[0]
    holes = [e for e in ep.entities if isinstance(e, Circle) and e.layer == "S-BOLT"]
    assert len(holes) == 8  # 4E: four rows of two, mirrored for the compression side
    scale = int(ep.scales[0].split(":")[1])
    assert holes[0].r == pytest.approx(28.575 / 2 / scale)  # 1 in. bolt, 1-1/8 in. hole
    assert any("PASS" in x for x in texts(ep))
    bp = build(doc, "CD-01")[0]
    rods = [e for e in bp.entities if isinstance(e, Circle) and e.layer == "S-BOLT"]
    assert len(rods) == 4
    assert "BY ENGINEER" in texts(bp)
    assert "NOT FOR FABRICATION" not in texts(bp)


def test_failing_design_is_marked_not_for_fabrication():
    doc = sample_project()
    doc.settings.connections["shear_tab"] = {"shear": 900e3, "beam_web": 8.0,
                                             "support_thickness": 12.0}  # fmt: skip
    sheet = build(doc, "CD-03")[0]
    assert "NOT FOR FABRICATION" in texts(sheet)
    assert any("design check is FAIL" in x for x in texts(sheet))


def test_exports():
    sheets = build_all(sample_project(), "2026-12-03")
    assert len(sheets) == 9
    s = sheets[0]
    svg = to_svg(s)
    root = ET.fromstring(svg)
    assert root.get("width") == "420.0mm"
    groups = {g.get("id") for g in root.iter("{http://www.w3.org/2000/svg}g")}
    assert {"S-GRID", "S-MEMBER", "S-DIM", "S-TITLE"} <= groups
    pdf = to_pdf(sheets)
    assert (
        pdf.startswith(b"%PDF")
        and pdf.count(b"/Type /Page\n") + pdf.count(b"/Type /Page\r") + pdf.count(b"/Type /Page ")
        >= 1
    )
    import pypdfium2 as pdfium

    doc = pdfium.PdfDocument(pdf)
    assert len(doc) == 9
    w, h = doc[0].get_size()
    assert w == pytest.approx(420 / 25.4 * 72, abs=0.5) and h == pytest.approx(
        297 / 25.4 * 72, abs=0.5
    )
    doc.close()
    png = to_png(s, 72)
    assert png.startswith(b"\x89PNG")
    dxf = ezdxf.read(io.StringIO(to_dxf(s).decode()))
    assert dxf.units == 4  # millimetres
    layers = {lay.dxf.name for lay in dxf.layers}
    assert {"S-GRID", "S-MEMBER"} <= layers
    assert dxf.layers.get("S-GRID").dxf.linetype == "CENTER"
    assert dxf.layers.get("S-MEMBER").dxf.lineweight == 50
    texts_dxf = [e.dxf.text for e in dxf.modelspace().query("TEXT")]
    assert "GA-01" in texts_dxf
    x0, y0, x1, y1 = bounds(s)
    assert x0 >= 0 and y0 >= 0 and x1 <= 420 and y1 <= 297 + 4


def test_saved_inputs_in_the_app_format():
    doc = sample_project()
    doc.codes.method = doc.codes.method.__class__("ASD")
    ep = dict(doc.settings.connections["end_plate"])
    ep["splice"] = False  # the app stores the support as a toggle
    gu = dict(doc.settings.connections["gusset"], shear_planes="2")
    doc.settings.connections = {**doc.settings.connections, "end_plate": ep, "gusset": gu}
    info = {d.number: d for d in catalogue(doc)}
    assert info["CD-02"].available and info["CD-04"].available, info["CD-02"].reason
    t = texts(build(doc, "CD-04")[0])
    assert any("ASD" in x for x in t)


def test_missing_section_database_is_reported_not_fatal(monkeypatch):
    from steel_engine.drawings import context
    from steel_engine.sections.aisc import SectionDatabaseMissing

    def missing(section):
        raise SectionDatabaseMissing("AISC Shapes Database v16.0 has not been imported")

    monkeypatch.setattr(context, "resolve", missing)
    doc = sample_project()
    sched = build(doc, "GA-05")[0]
    t = texts(sched)
    assert "not resolved" in " ".join(t) and any(x.endswith(" *") for x in t)
    ctx = context.build_context(doc)
    assert any("has not been imported" in w for w in ctx.warnings)
