import json

import pytest
from pydantic import ValidationError

from steel_engine import __version__
from steel_engine.core.codes import DesignMethod
from steel_engine.io import (
    CURRENT_SCHEMA_VERSION,
    MigrationError,
    content_hash,
    dumps,
    duplicate_project,
    load_project,
    loads,
    new_project,
    project_from_dict,
    save_project,
)


def test_new_project_defaults():
    p = new_project("Warehouse A", location="Riyadh")
    assert p.schema_version == CURRENT_SCHEMA_VERSION
    assert p.engine_version == __version__
    assert p.codes.steel.value == "AISC 360-22"
    assert p.codes.loads.value == "ASCE 7-22"
    assert p.codes.method is DesignMethod.LRFD
    assert p.settings.units.value == "SI"
    assert p.project.revision == "A"


def test_save_load_round_trip(tmp_path):
    p = new_project("Hangar 1", building_type="hangar", risk_category="III")
    path = save_project(p, tmp_path / "hangar")
    assert path.name == "hangar.sdp.json"
    loaded, applied = load_project(path)
    assert applied == []
    assert loaded == p


def test_serialisation_is_deterministic():
    p = new_project("Shed")
    assert dumps(p) == dumps(loads(dumps(p))[0])


def test_arabic_text_round_trip():
    p = new_project("مستودع الرياض", location="الرياض")
    assert loads(dumps(p))[0].project.name == "مستودع الرياض"
    assert "مستودع" in dumps(p)  # stored as UTF-8, not escaped


@pytest.mark.parametrize(
    "patch, message",
    [
        ({"project": {"name": ""}}, "at least 1 character"),
        ({"codes": {"steel": "AISC 360-16"}}, "AISC 360-22"),
        ({"codes": {"method": "WSD"}}, "LRFD"),
        ({"project": {"risk_category": "V"}}, "risk_category"),
        ({"surprise": 1}, "Extra inputs"),
        ({"model": {"load_cases": [{"id": "D", "type": "X"}]}}, "type"),
        (
            {"model": {"load_cases": [{"id": "D", "type": "D", "nodal_loads": [{"node": 9}]}]}},
            "missing nodes [9]",
        ),
        (
            {"model": {"combinations": [{"id": "C1", "method": "LRFD", "factors": {"D": 1.4}}]}},
            "unknown load cases",
        ),
        ({"model": {"nodes": [{"id": 1, "x": 0, "y": 0, "z": 0}] * 2}}, "Duplicate node"),
    ],
)
def test_invalid_input_rejected(patch, message):
    raw = json.loads(dumps(new_project("Valid")))
    for key, value in patch.items():
        if isinstance(value, dict) and isinstance(raw.get(key), dict):
            raw[key].update(value)
        else:
            raw[key] = value
    with pytest.raises(ValidationError) as err:
        project_from_dict(raw)
    assert message in str(err.value)


def test_migration_from_0_9_0():
    raw = json.loads(dumps(new_project("Old file")))
    raw["schema_version"] = "0.9.0"
    raw["project"]["units"] = "US"
    del raw["settings"]
    project, applied = project_from_dict(raw)
    assert applied == [
        "0.9.0 -> 1.0.0",
        "1.0.0 -> 1.1.0",
        "1.1.0 -> 1.2.0",
        "1.2.0 -> 1.3.0",
        "1.3.0 -> 1.4.0",
        "1.4.0 -> 1.5.0",
    ]
    assert project.settings.units.value == "US"


def test_newer_schema_is_refused():
    raw = json.loads(dumps(new_project("Future")))
    raw["schema_version"] = "9.0.0"
    with pytest.raises(MigrationError, match="newer"):
        project_from_dict(raw)


def test_missing_schema_version_is_refused():
    raw = json.loads(dumps(new_project("No version")))
    del raw["schema_version"]
    with pytest.raises(MigrationError):
        project_from_dict(raw)


def test_duplicate_gets_new_identity():
    p = new_project("Carport")
    copy = duplicate_project(p)
    assert copy.project.id != p.project.id
    assert copy.project.name == "Carport (copy)"
    assert content_hash(copy) == content_hash(p)


def test_content_hash_ignores_metadata_but_not_inputs():
    p = new_project("Canopy")
    renamed = p.model_copy(update={"project": p.project.model_copy(update={"name": "X"})})
    assert content_hash(renamed) == content_hash(p)
    asd = p.model_copy(update={"codes": p.codes.model_copy(update={"method": DesignMethod.ASD})})
    assert content_hash(asd) != content_hash(p)


def test_phase1_file_migrates_to_current():
    """A project file saved by the Phase 1 release (schema 1.0.0)."""
    from pathlib import Path

    from steel_engine.io import load_project

    path = Path(__file__).resolve().parents[1] / "fixtures" / "phase1_schema_1_0_0.sdp.json"
    project, applied = load_project(path)
    assert applied == [
        "1.0.0 -> 1.1.0",
        "1.1.0 -> 1.2.0",
        "1.2.0 -> 1.3.0",
        "1.3.0 -> 1.4.0",
        "1.4.0 -> 1.5.0",
    ]
    assert project.model.plane == "3D"
    assert project.model.nodes == []
    assert project.project.name == "Phase 1 warehouse"


def test_phase2_file_migrates_to_current():
    """A project saved by the Phase 2 release (schema 1.1.0) with a 3D frame model."""
    from pathlib import Path

    from steel_engine.io import load_project

    path = Path(__file__).resolve().parents[1] / "fixtures" / "phase2_schema_1_1_0.sdp.json"
    project, applied = load_project(path)
    assert applied == ["1.1.0 -> 1.2.0", "1.2.0 -> 1.3.0", "1.3.0 -> 1.4.0", "1.4.0 -> 1.5.0"]
    assert len(project.model.members) == 76
    assert project.model.load_cases == [] and project.model.combinations == []
    assert project.model.template is not None
