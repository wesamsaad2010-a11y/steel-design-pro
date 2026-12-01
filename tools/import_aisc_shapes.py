"""Import the official AISC Shapes Database v16.0 Excel file.

Usage:
    python tools/import_aisc_shapes.py path/to/aisc-shapes-database-v16.0.xlsx

Copies the U.S. customary columns listed in steel_engine.sections.aisc.COLUMNS
unchanged into a CSV, and writes a manifest with the source file's SHA-256,
the sheet name and the row count. No values are edited.
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from openpyxl import load_workbook
from steel_engine.sections.aisc import COLUMNS, CSV_PATH, DATABASE_NAME, MANIFEST_PATH


def main(src: Path) -> None:
    digest = hashlib.sha256(src.read_bytes()).hexdigest()
    wb = load_workbook(src, read_only=True, data_only=True)
    sheet = next(ws for ws in wb.worksheets if "database" in ws.title.lower())
    rows = sheet.iter_rows(values_only=True)
    header = [str(h).strip() if h is not None else "" for h in next(rows)]
    # The sheet repeats every column name for metric units; the first
    # occurrence is the U.S. customary column.
    index = {}
    for i, name in enumerate(header):
        index.setdefault(name, i)
    missing = [c for c in COLUMNS if c not in index]
    if missing:
        raise SystemExit(f"Columns not found in {sheet.title!r}: {missing}")
    count = 0
    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    with CSV_PATH.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(COLUMNS)
        for row in rows:
            if not row or row[index["Type"]] in (None, ""):
                continue
            writer.writerow(
                ["" if row[index[c]] is None else row[index[c]] for c in COLUMNS]
            )
            count += 1
    MANIFEST_PATH.write_text(
        json.dumps(
            {
                "database": DATABASE_NAME,
                "source_file": src.name,
                "source_sha256": digest,
                "sheet": sheet.title,
                "rows": count,
                "imported_at": datetime.now(UTC).replace(microsecond=0).isoformat(),
                "columns": list(COLUMNS),
                "units": "U.S. customary as published (in, in^2, in^3, in^4, in^6, lb/ft)",
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Imported {count} shapes from {sheet.title!r} -> {CSV_PATH}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]))
