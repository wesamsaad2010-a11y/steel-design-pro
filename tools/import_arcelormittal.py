"""Import European sections from the ArcelorMittal "Sections and Merchant Bars"
Excel catalogue (sheets "EN sections" and "EN Channels").

Usage:
    python tools/import_arcelormittal.py "Sections and Merchant Bars-ArcelorMittal_V2026-2.xlsx"

Values are copied unchanged; only Iw is multiplied by 1000 where the
catalogue publishes it in units of 10^3 cm^6. Rows are kept only when every
property needed by the engine is published.
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from openpyxl import load_workbook
from steel_engine.sections.european import COLUMNS, CSV_PATH, MANIFEST_PATH

# catalogue header -> our column
HEADERS = {
    "G": "G",
    "h": "h",
    "b": "b",
    "tw": "tw",
    "tf": "tf",
    "r": "r",
    "A": "A",
    "Iy": "Iy",
    "Wel.y": "Wel_y",
    "Wel,y": "Wel_y",
    "Wpl.y": "Wpl_y",
    "Wpl,y": "Wpl_y",
    "iy": "iy",
    "Iz": "Iz",
    "Wel.z": "Wel_z",
    "Wel,z": "Wel_z",
    "Wpl.z": "Wpl_z",
    "Wpl,z": "Wpl_z",
    "iz": "iz",
    "It": "It",
    "Iw": "Iw",
    "ys": "ys",
    "ym": "ym",
}
SERIES = {
    "IPE": "IPE",
    "HE": "HE",
    "HL": "HL",
    "HLZ": "HL",
    "HD": "HD",
    "HP": "HP_EN",
    "UBP": "HP_EN",
    "UB": "UB",
    "UC": "UC",
}
CHANNEL_PREFIX = {"UPE": "UPE", "UPN": "UPN", "PFC": "PFC"}


def _header_map(rows: list[tuple[object, ...]]) -> tuple[dict[str, int], set[int]]:
    # Property names sit in row 4, except "G" which the catalogue puts in row 3.
    scale_row = rows[5]
    cols: dict[str, int] = {}
    for names in (rows[3], rows[2]):
        for i, raw in enumerate(names):
            key = HEADERS.get(str(raw).strip()) if raw is not None else None
            if key and key not in cols:
                cols[key] = i
    thousands = {i for i, v in enumerate(scale_row) if str(v).strip() == "x103"}
    return cols, thousands


def _read(ws, designation_col: int, channels: bool) -> list[dict[str, object]]:  # type: ignore[no-untyped-def]
    rows = list(ws.iter_rows(values_only=True))
    cols, thousands = _header_map(rows)
    if "Iw" not in cols or cols["Iw"] not in thousands:
        raise SystemExit(f"{ws.title}: Iw column or its x10^3 marker not found")
    out = []
    family = None
    for row in rows[6:]:
        label = row[designation_col] if len(row) > designation_col else None
        series = row[designation_col] if not channels else None
        if not channels and isinstance(series, str) and (row[cols["h"]] in (None, "")):
            family = SERIES.get(series.split()[0])
            continue
        if not isinstance(label, str) or not isinstance(row[cols["A"]], (int, float)):
            continue
        fam = CHANNEL_PREFIX.get(label.split()[0]) if channels else family
        if fam is None:
            continue
        rec: dict[str, object] = {"family": fam, "designation": " ".join(label.split())}
        complete = True
        for key in COLUMNS[2:]:
            if key not in cols:
                rec[key] = ""
                continue
            v = row[cols[key]]
            if not isinstance(v, (int, float)):
                if key in ("ys", "ym", "r"):
                    rec[key] = ""
                    continue
                complete = False
                break
            rec[key] = v * 1000 if key == "Iw" else v
        if complete:
            out.append(rec)
    return out


def main(src: Path) -> None:
    wb = load_workbook(src, read_only=True, data_only=True)
    version = next(
        (str(r[2]) for r in wb["EN sections"].iter_rows(max_row=1, values_only=True)),
        "?",
    )
    records = _read(wb["EN sections"], 2, channels=False) + _read(
        wb["EN Channels"], 1, True
    )
    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    with CSV_PATH.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(records)
    counts: dict[str, int] = {}
    for r in records:
        counts[str(r["family"])] = counts.get(str(r["family"]), 0) + 1
    MANIFEST_PATH.write_text(
        json.dumps(
            {
                "database": f"ArcelorMittal Sections and Merchant Bars V{version} (EN 10365)",
                "source_file": src.name,
                "source_sha256": hashlib.sha256(src.read_bytes()).hexdigest(),
                "sheets": ["EN sections", "EN Channels"],
                "rows": len(records),
                "families": counts,
                "imported_at": datetime.now(UTC).replace(microsecond=0).isoformat(),
                "units": "as published: mm, kg/m, cm^2, cm^3, cm^4, cm^6 (Iw converted from 10^3 cm^6)",
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Imported {len(records)} sections: {counts}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]))
