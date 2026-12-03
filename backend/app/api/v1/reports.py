"""Phase 8 endpoint: the structural calculation report (PDF) of a project.
The request carries the project document; every calculation is re-run."""

from __future__ import annotations

import re
from typing import Any

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from steel_engine.io import MigrationError, project_from_dict
from steel_engine.reports import ReportOptions, make_report

router = APIRouter(prefix="/api/v1/reports", tags=["reports"])


class ReportIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    document: dict[str, Any]
    include_drawings: bool = Field(default=True, description="append the drawing sheets (A3)")
    date: str | None = Field(default=None, max_length=20, description="report date")


def _safe(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", s).strip("_") or "project"


@router.post("/pdf")
def report_pdf(body: ReportIn) -> Response:
    try:
        doc, _ = project_from_dict(body.document)
    except (ValidationError, MigrationError) as exc:
        raise HTTPException(status_code=422, detail=f"Invalid project document: {exc}") from None
    rep = make_report(doc, ReportOptions(include_drawings=body.include_drawings, date=body.date))
    name = f"{_safe(doc.project.name)}_Rev{_safe(doc.project.revision)}_report.pdf"
    return Response(
        rep.pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{name}"',
            "X-Report-Pages": str(rep.pages),
            "X-Report-Status": rep.overall,
            "X-Report-Items": str(rep.items),
            "X-Report-Fails": str(rep.fails),
            "X-Report-Max-Ratio": "" if rep.max_ratio is None else f"{rep.max_ratio:.3f}",
        },
    )
