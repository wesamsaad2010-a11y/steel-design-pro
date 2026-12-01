"""Write schema/project.schema.json from the engine's Pydantic models."""

import json
from pathlib import Path

from steel_engine.io.schema import ProjectFile

OUT = Path(__file__).resolve().parents[1] / "schema" / "project.schema.json"

if __name__ == "__main__":
    schema = ProjectFile.model_json_schema(mode="serialization")
    OUT.write_text(
        json.dumps(schema, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(f"Wrote {OUT}")
