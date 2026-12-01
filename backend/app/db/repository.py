"""Project persistence. All validation goes through the engine's project file models."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session
from steel_engine.io import ProjectFile, content_hash, dumps, loads

from app.db.models import ProjectRecord


class NotFound(Exception):
    pass


class VersionConflict(Exception):
    def __init__(self, current: int) -> None:
        super().__init__(f"Project was changed by another save (current version {current})")
        self.current = current


def _now() -> datetime:
    return datetime.now(UTC).replace(microsecond=0)


def _to_record(project: ProjectFile, record: ProjectRecord | None = None) -> ProjectRecord:
    record = record or ProjectRecord(id=project.project.id, version=0)
    record.name = project.project.name
    record.building_type = project.project.building_type.value
    record.archived = project.project.archived
    record.schema_version = project.schema_version
    record.content_hash = content_hash(project)
    record.created_at = project.project.created_at
    record.updated_at = project.project.updated_at
    record.document = dumps(project)
    record.version = (record.version or 0) + 1
    return record


def document(record: ProjectRecord) -> ProjectFile:
    return loads(record.document)[0]


def list_projects(session: Session, include_archived: bool) -> list[ProjectRecord]:
    stmt = select(ProjectRecord).order_by(ProjectRecord.updated_at.desc())
    if not include_archived:
        stmt = stmt.where(ProjectRecord.archived.is_(False))
    return list(session.scalars(stmt))


def get(session: Session, project_id: str) -> ProjectRecord:
    record = session.get(ProjectRecord, project_id)
    if record is None:
        raise NotFound(project_id)
    return record


def exists(session: Session, project_id: str) -> bool:
    return session.get(ProjectRecord, project_id) is not None


def insert(session: Session, project: ProjectFile) -> ProjectRecord:
    record = _to_record(project)
    session.add(record)
    session.commit()
    return record


def update(
    session: Session, project: ProjectFile, expected_version: int | None
) -> ProjectRecord:
    record = get(session, project.project.id)
    if expected_version is not None and expected_version != record.version:
        raise VersionConflict(record.version)
    stored = document(record)
    info = project.project.model_copy(
        update={"created_at": stored.project.created_at, "updated_at": _now()}
    )
    project = project.model_copy(update={"project": info})
    _to_record(project, record)
    session.commit()
    return record
