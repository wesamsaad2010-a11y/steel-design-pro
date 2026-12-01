from __future__ import annotations

import json
from typing import Annotated, Any
from urllib.parse import quote

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Request, Response
from pydantic import ValidationError
from sqlalchemy.orm import Session
from steel_engine import __version__ as engine_version
from steel_engine.core.codes import SUPPORTED_EDITION_SETS
from steel_engine.io import (
    CURRENT_SCHEMA_VERSION,
    FILE_EXTENSION,
    MigrationError,
    duplicate_project,
    new_project,
    project_from_dict,
)
from steel_engine.io.schema import CodeSelection, ProjectSettings
from steel_engine.modules import MODULES

from app import API_VERSION
from app.api.v1.schemas import (
    DuplicateRequest,
    HealthResponse,
    ModuleInfo,
    ProjectCreate,
    ProjectEnvelope,
    ProjectSave,
    ProjectSummary,
)
from app.db import repository as repo
from app.db.models import ProjectRecord
from app.db.session import iter_session

router = APIRouter(prefix="/api/v1")


def get_session(request: Request):  # type: ignore[no-untyped-def]
    yield from iter_session(request.app.state.session_factory)


SessionDep = Annotated[Session, Depends(get_session)]


def _envelope(record: ProjectRecord, migrations: list[str] | None = None) -> ProjectEnvelope:
    return ProjectEnvelope(
        version=record.version,
        content_hash=record.content_hash,
        migrations_applied=migrations or [],
        document=repo.document(record),
    )


def _summary(record: ProjectRecord) -> ProjectSummary:
    return ProjectSummary(
        id=record.id,
        name=record.name,
        building_type=record.building_type,
        archived=record.archived,
        version=record.version,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


def _get_or_404(session: Session, project_id: str) -> ProjectRecord:
    try:
        return repo.get(session, project_id)
    except repo.NotFound:
        raise HTTPException(status_code=404, detail="Project not found") from None


@router.get("/health", response_model=HealthResponse, tags=["system"])
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        api_version=API_VERSION,
        engine_version=engine_version,
        schema_version=CURRENT_SCHEMA_VERSION,
        supported_codes=[
            {"steel": steel.value, "loads": loads.value} for steel, loads in SUPPORTED_EDITION_SETS
        ],
        modules=[
            ModuleInfo(key=m.key, name=m.name, phase=m.phase, status=m.status.value)
            for m in MODULES
        ],
    )


@router.get("/projects", response_model=list[ProjectSummary], tags=["projects"])
def list_projects(
    session: SessionDep, include_archived: bool = Query(default=False)
) -> list[ProjectSummary]:
    return [_summary(r) for r in repo.list_projects(session, include_archived)]


@router.post("/projects", response_model=ProjectEnvelope, status_code=201, tags=["projects"])
def create_project(body: ProjectCreate, session: SessionDep) -> ProjectEnvelope:
    project = new_project(
        body.name,
        location=body.location,
        client=body.client,
        engineer=body.engineer,
        description=body.description,
        building_type=body.building_type,
        risk_category=body.risk_category,
    )
    project = project.model_copy(
        update={
            "codes": CodeSelection(method=body.method),
            "settings": ProjectSettings(units=body.units),
        }
    )
    return _envelope(repo.insert(session, project))


@router.get("/projects/{project_id}", response_model=ProjectEnvelope, tags=["projects"])
def get_project(project_id: str, session: SessionDep) -> ProjectEnvelope:
    return _envelope(_get_or_404(session, project_id))


@router.put("/projects/{project_id}", response_model=ProjectEnvelope, tags=["projects"])
def save_project(project_id: str, body: ProjectSave, session: SessionDep) -> ProjectEnvelope:
    if body.document.project.id != project_id:
        raise HTTPException(status_code=422, detail="Document id does not match URL")
    _get_or_404(session, project_id)
    try:
        record = repo.update(session, body.document, body.expected_version)
    except repo.VersionConflict as exc:
        raise HTTPException(
            status_code=409, detail={"message": str(exc), "current_version": exc.current}
        ) from None
    return _envelope(record)


@router.post(
    "/projects/{project_id}/duplicate",
    response_model=ProjectEnvelope,
    status_code=201,
    tags=["projects"],
)
def duplicate(
    project_id: str, session: SessionDep, body: DuplicateRequest | None = None
) -> ProjectEnvelope:
    source = repo.document(_get_or_404(session, project_id))
    copy = duplicate_project(source, body.name if body else None)
    return _envelope(repo.insert(session, copy))


def _set_archived(session: Session, project_id: str, archived: bool) -> ProjectEnvelope:
    record = _get_or_404(session, project_id)
    project = repo.document(record)
    project = project.model_copy(
        update={"project": project.project.model_copy(update={"archived": archived})}
    )
    return _envelope(repo.update(session, project, expected_version=None))


@router.post("/projects/{project_id}/archive", response_model=ProjectEnvelope, tags=["projects"])
def archive(project_id: str, session: SessionDep) -> ProjectEnvelope:
    return _set_archived(session, project_id, True)


@router.post("/projects/{project_id}/unarchive", response_model=ProjectEnvelope, tags=["projects"])
def unarchive(project_id: str, session: SessionDep) -> ProjectEnvelope:
    return _set_archived(session, project_id, False)


@router.get("/projects/{project_id}/export", tags=["projects"])
def export(project_id: str, session: SessionDep) -> Response:
    record = _get_or_404(session, project_id)
    # HTTP headers are Latin-1: send an ASCII fallback name plus the UTF-8 name
    # (RFC 6266 / RFC 5987) so Arabic project names survive.
    ascii_name = (
        "".join(c if (c.isascii() and c.isalnum()) or c in "-_" else "_" for c in record.name)[
            :60
        ].strip("_")
        or "project"
    )
    utf8_name = quote(f"{record.name[:60]}{FILE_EXTENSION}", safe="")
    return Response(
        content=record.document.encode("utf-8"),
        media_type="application/json",
        headers={
            "Content-Disposition": (
                f'attachment; filename="{ascii_name}{FILE_EXTENSION}"; '
                f"filename*=UTF-8''{utf8_name}"
            )
        },
    )


@router.post("/projects/import", response_model=ProjectEnvelope, status_code=201, tags=["projects"])
def import_project(session: SessionDep, raw: Annotated[dict[str, Any], Body()]) -> ProjectEnvelope:
    """Import a .sdp.json document. Older schema versions are migrated.

    If a project with the same id already exists, the import is stored as a
    copy with a new id, so existing projects are never overwritten.
    """
    try:
        project, applied = project_from_dict(raw)
    except MigrationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    except ValidationError as exc:
        raise HTTPException(
            status_code=422, detail=json.loads(exc.json(include_url=False))
        ) from None
    if repo.exists(session, project.project.id):
        project = duplicate_project(project, project.project.name)
    return _envelope(repo.insert(session, project), applied)
