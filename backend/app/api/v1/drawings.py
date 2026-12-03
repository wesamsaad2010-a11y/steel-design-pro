"""Phase 7 endpoints: the drawing list of a project and drawing exports
(PDF, DXF, SVG, PNG). The request carries the project document."""

from __future__ import annotations

import re
from dataclasses import asdict
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from steel_engine.drawings import (
    DrawingError,
    build,
    build_all,
    catalogue,
    to_dxf,
    to_pdf,
    to_png,
    to_svg,
)
from steel_engine.io import MigrationError, project_from_dict
from steel_engine.io.schema import ProjectFile

router = APIRouter(prefix="/api/v1/drawings", tags=["drawings"])

Format = Literal["pdf", "dxf", "svg", "png"]
MEDIA = {
    "pdf": "application/pdf",
    "dxf": "image/vnd.dxf",
    "svg": "image/svg+xml",
    "png": "image/png",
}


class DrawingItem(BaseModel):
    number: str
    title: str
    kind: str
    available: bool
    reason: str


class ListIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    document: dict[str, Any]


class RenderIn(ListIn):
    number: str = Field(min_length=1, max_length=20, description="e.g. GA-01; ALL for the set")
    format: Format = "pdf"
    sheet: int = Field(default=0, ge=0, description="sheet of a multi-sheet drawing (not PDF)")
    dpi: int = Field(default=150, ge=50, le=400, description="PNG resolution")
    date: str | None = Field(default=None, max_length=20, description="date in the title block")


def _doc(raw: dict[str, Any]) -> ProjectFile:
    try:
        doc, _ = project_from_dict(raw)
    except (ValidationError, MigrationError) as exc:
        raise HTTPException(status_code=422, detail=f"Invalid project document: {exc}") from None
    return doc


def _safe(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", s).strip("_") or "project"


@router.post("/list", response_model=list[DrawingItem])
def list_drawings(body: ListIn) -> list[DrawingItem]:
    return [DrawingItem(**asdict(d)) for d in catalogue(_doc(body.document))]


@router.post("/render")
def render(body: RenderIn) -> Response:
    doc = _doc(body.document)
    try:
        sheets = (
            build_all(doc, body.date)
            if body.number == "ALL"
            else build(doc, body.number, body.date)
        )
    except DrawingError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    if not sheets:
        raise HTTPException(status_code=422, detail="No drawings are available for this project")
    name = f"{_safe(doc.project.name)}_{_safe(body.number)}"
    if body.format == "pdf":
        content = to_pdf(sheets)
    else:
        if body.sheet >= len(sheets):
            raise HTTPException(status_code=422, detail=f"{body.number} has {len(sheets)} sheet(s)")
        sheet = sheets[body.sheet]
        if len(sheets) > 1:
            name = f"{_safe(doc.project.name)}_{_safe(sheet.number)}"
        if body.format == "svg":
            content = to_svg(sheet).encode()
        elif body.format == "dxf":
            content = to_dxf(sheet)
        else:
            content = to_png(sheet, body.dpi)
    return Response(
        content,
        media_type=MEDIA[body.format],
        headers={
            "Content-Disposition": f'attachment; filename="{name}.{body.format}"',
            "X-Sheet-Count": str(len(sheets)),
        },
    )
