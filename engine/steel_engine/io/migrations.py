"""Schema migrations for project files.

Each migration is a pure function from one schema version's raw dict to the
next. Register new steps in ``MIGRATIONS`` in order. Every step must have a
test that loads a saved file from the older version.
"""

from __future__ import annotations

import copy
from collections.abc import Callable
from typing import Any

from steel_engine.io.schema import CURRENT_SCHEMA_VERSION

Migration = Callable[[dict[str, Any]], dict[str, Any]]


class MigrationError(ValueError):
    pass


def _from_0_9_0(doc: dict[str, Any]) -> dict[str, Any]:
    """0.9.0 (pre-release draft) -> 1.0.0.

    0.9.0 kept ``units`` at the top level of ``project``; 1.0.0 moves it to
    ``settings.units``. Kept as the reference example of a migration step.
    """
    out = copy.deepcopy(doc)
    project = out.setdefault("project", {})
    units = project.pop("units", None)
    settings = out.setdefault("settings", {})
    if units is not None and "units" not in settings:
        settings["units"] = units
    out["schema_version"] = "1.0.0"
    return out


def _from_1_0_0(doc: dict[str, Any]) -> dict[str, Any]:
    """1.0.0 -> 1.1.0: structural model items defined; add ``plane`` and ``template``.

    1.0.0 files could only hold empty model collections, so no data changes.
    """
    out = copy.deepcopy(doc)
    model = out.setdefault("model", {})
    model.setdefault("plane", "3D")
    model.setdefault("template", None)
    out["schema_version"] = "1.1.0"
    return out


def _from_1_1_0(doc: dict[str, Any]) -> dict[str, Any]:
    """1.1.0 -> 1.2.0: load cases and combinations defined.

    1.1.0 files could only hold empty load lists, so no data changes.
    """
    out = copy.deepcopy(doc)
    model = out.setdefault("model", {})
    model.setdefault("load_cases", [])
    model.setdefault("combinations", [])
    out["schema_version"] = "1.2.0"
    return out


def _from_1_2_0(doc: dict[str, Any]) -> dict[str, Any]:
    """1.2.0 -> 1.3.0: member design inputs (defaults: member lengths)."""
    out = copy.deepcopy(doc)
    out.setdefault("model", {}).setdefault("member_design", [])
    out["schema_version"] = "1.3.0"
    return out


def _from_1_3_0(doc: dict[str, Any]) -> dict[str, Any]:
    """1.3.0 -> 1.4.0: purlin and girt design inputs."""
    out = copy.deepcopy(doc)
    out.setdefault("settings", {}).setdefault("purlins", {})
    out["schema_version"] = "1.4.0"
    return out


def _from_1_4_0(doc: dict[str, Any]) -> dict[str, Any]:
    """1.4.0 -> 1.5.0: connection design inputs."""
    out = copy.deepcopy(doc)
    out.setdefault("settings", {}).setdefault("connections", {})
    out["schema_version"] = "1.5.0"
    return out


# from_version -> (to_version, function)
MIGRATIONS: dict[str, tuple[str, Migration]] = {
    "0.9.0": ("1.0.0", _from_0_9_0),
    "1.0.0": ("1.1.0", _from_1_0_0),
    "1.1.0": ("1.2.0", _from_1_1_0),
    "1.2.0": ("1.3.0", _from_1_2_0),
    "1.3.0": ("1.4.0", _from_1_3_0),
    "1.4.0": ("1.5.0", _from_1_4_0),
}


def _version_tuple(version: str) -> tuple[int, ...]:
    try:
        return tuple(int(part) for part in version.split("."))
    except ValueError as exc:
        raise MigrationError(f"Invalid schema_version {version!r}") from exc


def migrate(doc: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """Migrate a raw project dict to the current schema version.

    Returns the migrated dict and the list of steps applied, e.g.
    ``["0.9.0 -> 1.0.0"]``. Raises ``MigrationError`` for unknown or newer
    versions; a file from a newer app version is never silently downgraded.
    """
    version = doc.get("schema_version")
    if not isinstance(version, str):
        raise MigrationError("Project file has no schema_version")
    if _version_tuple(version) > _version_tuple(CURRENT_SCHEMA_VERSION):
        raise MigrationError(
            f"Project file schema {version} is newer than this engine supports "
            f"({CURRENT_SCHEMA_VERSION}). Update the application."
        )
    applied: list[str] = []
    current = doc
    while version != CURRENT_SCHEMA_VERSION:
        step = MIGRATIONS.get(version)
        if step is None:
            raise MigrationError(f"No migration path from schema {version}")
        target, func = step
        current = func(current)
        applied.append(f"{version} -> {target}")
        version = target
    return current, applied
