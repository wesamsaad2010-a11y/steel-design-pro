"""Reading, writing and copying project files."""

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from steel_engine import __version__
from steel_engine.io.migrations import migrate
from steel_engine.io.schema import ProjectFile, ProjectInfo

FILE_EXTENSION = ".sdp.json"


def new_project(name: str, **info: Any) -> ProjectFile:
    """Create a new, empty project with default code selection and settings."""
    return ProjectFile(project=ProjectInfo(name=name, **info), engine_version=__version__)


def project_from_dict(raw: dict[str, Any]) -> tuple[ProjectFile, list[str]]:
    """Validate a raw dict, migrating older schema versions first.

    Returns the project and the list of migration steps applied.
    """
    migrated, applied = migrate(raw)
    return ProjectFile.model_validate(migrated), applied


def project_to_dict(project: ProjectFile) -> dict[str, Any]:
    return project.model_dump(mode="json")


def dumps(project: ProjectFile) -> str:
    """Serialise deterministically (sorted keys, 2-space indent, UTF-8)."""
    return json.dumps(project_to_dict(project), indent=2, sort_keys=True, ensure_ascii=False)


def loads(text: str) -> tuple[ProjectFile, list[str]]:
    raw = json.loads(text)
    if not isinstance(raw, dict):
        raise ValueError("Project file must contain a JSON object")  # noqa: TRY004
    return project_from_dict(raw)


def save_project(project: ProjectFile, path: str | Path) -> Path:
    target = Path(path)
    if not target.name.endswith(FILE_EXTENSION):
        target = target.with_name(target.name + FILE_EXTENSION)
    target.write_text(dumps(project) + "\n", encoding="utf-8")
    return target


def load_project(path: str | Path) -> tuple[ProjectFile, list[str]]:
    return loads(Path(path).read_text(encoding="utf-8"))


def content_hash(project: ProjectFile) -> str:
    """SHA-256 of the engineering inputs (codes, settings, model).

    Project metadata and stored results are excluded, so renaming a project
    does not invalidate results, but any model change does.
    """
    payload = {
        "codes": project.codes.model_dump(mode="json"),
        "settings": project.settings.model_dump(mode="json"),
        "model": project.model.model_dump(mode="json"),
    }
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(blob).hexdigest()


def duplicate_project(project: ProjectFile, new_name: str | None = None) -> ProjectFile:
    """Copy a project with a new id, fresh timestamps and revision A."""
    now = datetime.now(UTC).replace(microsecond=0)
    info = project.project.model_copy(
        update={
            "id": str(uuid.uuid4()),
            "name": new_name or f"{project.project.name} (copy)",
            "revision": "A",
            "archived": False,
            "created_at": now,
            "updated_at": now,
        }
    )
    return project.model_copy(update={"project": info}, deep=True)
