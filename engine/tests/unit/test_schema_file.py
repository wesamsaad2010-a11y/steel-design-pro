"""The committed JSON Schema must match the Pydantic models."""

import json
from pathlib import Path

import jsonschema

from steel_engine.io import dumps, new_project
from steel_engine.io.schema import ProjectFile

SCHEMA_PATH = Path(__file__).resolve().parents[3] / "schema" / "project.schema.json"


def test_committed_schema_is_current():
    committed = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    assert committed == ProjectFile.model_json_schema(mode="serialization"), (
        "Run: python tools/export_schema.py"
    )


def test_new_project_validates_against_json_schema():
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    jsonschema.validate(json.loads(dumps(new_project("Schema check"))), schema)
