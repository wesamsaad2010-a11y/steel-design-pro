"""Phase 8: the structural calculation report."""

from __future__ import annotations

import pypdfium2 as pdfium
import pytest
from drawing_fixtures import sample_project
from report_fixtures import loaded_project

from steel_engine.core.units import MM_PER_FOOT, N_PER_KIP
from steel_engine.design.members import run_design
from steel_engine.io.schema import ProjectFile, ProjectInfo
from steel_engine.reports import ReportOptions, compute, make_report
from steel_engine.reports.document import NOT_APPROVED, conn_unit, shape, summarise
from steel_engine.reports.units import Units, num


def _text(pdf: bytes) -> tuple[str, int]:
    doc = pdfium.PdfDocument(pdf)
    try:
        pages = [doc[i].get_textpage().get_text_range() for i in range(len(doc))]
        return "\n".join(pages).replace("\r", ""), len(doc)
    finally:
        doc.close()


@pytest.fixture(scope="module")
def frame_report() -> tuple[str, int, object]:
    rep = make_report(loaded_project(single_frame=True), ReportOptions(date="2026-12-03"))
    text, n = _text(rep.pdf)
    return text, n, rep


SECTIONS = [
    "Contents", "Project information", "Revision information", "Design codes and standards",
    "Design assumptions", "Geometry", "Materials", "Sections", "Load cases", "Wind loads",
    "Snow and rain loads", "Seismic loads", "Load combinations", "Analysis method",
    "Equilibrium check", "Support reactions", "Displacements", "Deflected shape",
    "Axial force", "Major-axis shear", "Major-axis moment", "Torsion", "Member force envelope",
    "Member design", "Governing checks", "Purlins and girts", "Connections",
    "Demand to capacity ratios", "Deflection checks", "Drawings", "Limitations",
    "Final summary",
]  # fmt: skip


def test_report_has_every_section(frame_report):
    text, n, rep = frame_report
    assert rep.pdf.startswith(b"%PDF")
    for title in SECTIONS:
        assert title in text, title
    assert f"Page 2 of {n}" in text and f"Page {n} of {n}" in text
    assert rep.pages == n
    assert "Figure 1." in text and "Table 1." in text


def test_report_never_claims_approval(frame_report):
    text, _, _ = frame_report
    flat = " ".join(text.split())
    assert " ".join(NOT_APPROVED.split()) in flat
    low = flat.lower()
    for claim in ("has been approved", "is approved", "approved for construction", "stamped by:"):
        assert claim not in low, claim


def test_results_are_traceable_to_the_engine(frame_report):
    """Each member ratio printed equals the engine design, with its combination."""
    text, _, rep = frame_report
    doc = loaded_project(single_frame=True)
    d = run_design(doc.model, "LRFD")
    variants = {v.id: v.combination for v in d.variants}
    for md in d.members:
        assert md.ratio is not None
        assert f"{md.ratio:.3f}" in text
        gov = next(c for c in md.checks if c.name == md.governing)
        assert gov.clause.split(",")[0] in text
        assert variants[gov.combination] in text
    # failures are reported, not hidden
    assert rep.overall == "FAIL" and rep.fails >= 1
    assert "FAIL" in text and "NOT_VALIDATED" in text


def test_snow_not_generated_is_stated(frame_report):
    text, _, _ = frame_report
    assert "does not generate snow" in " ".join(text.split())


def test_summary_counts_purlins_and_connections():
    rd = compute(loaded_project(single_frame=True), "2026-12-03")
    assert [p.surface for p in rd.purlins] == ["roof", "wall"]
    assert all(p.result is not None for p in rd.purlins)
    assert {c.key for c in rd.connections} == {"base_plate", "end_plate", "shear_tab", "gusset"}
    sm = summarise(rd)
    assert sm["items"] == len(rd.design.members) + len(rd.design.serviceability) + 2 + 4


def test_empty_model_is_reported_as_not_run():
    doc = ProjectFile(project=ProjectInfo(name="Empty"))
    rep = make_report(doc, ReportOptions(include_drawings=False))
    text, _ = _text(rep.pdf)
    assert "NOT RUN" in text and rep.overall == "INCOMPLETE"
    assert "The model has no members." in text


def test_us_units_and_without_drawings():
    doc = sample_project(connections=False, purlins=False)
    doc.settings.units = type(doc.settings.units)("US")
    with_d = make_report(doc, ReportOptions(include_drawings=True))
    without = make_report(doc, ReportOptions(include_drawings=False))
    text, _ = _text(without.pdf)
    assert "kip" in text and "ksi" in text
    assert without.pages < with_d.pages


def test_arabic_project_name():
    doc = sample_project(connections=False, purlins=False)
    doc.project.name = "مستودع الرياض"
    rep = make_report(doc, ReportOptions(include_drawings=False))
    assert rep.pdf.startswith(b"%PDF")
    s = shape("مستودع")
    assert s and s != ""


def test_units():
    us, si = Units("US"), Units("SI")
    assert us.value("force", N_PER_KIP) == pytest.approx(1.0)
    assert us.value("moment", N_PER_KIP * MM_PER_FOOT) == pytest.approx(1.0)
    assert si.value("moment", 1e6) == 1.0 and si.value("force", 1e3) == 1.0
    assert si.fmt("force", 1e-9) == "0"  # solver round-off
    assert num(1234.6, 3) == "1235" and num(0.012345, 3) == "0.0123"
    assert conn_unit("shear_tab", "weld") == "force_per_length"
    assert conn_unit("gusset", "weld") == "force"
