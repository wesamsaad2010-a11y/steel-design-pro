# Architecture

The approved technical feasibility assessment (2026-12-01) is the reference:
https://claude.ai/artifact/Riab911PYu5zkPZDwDbDK6

Summary:

- **Phone (Flutter):** modelling and review surface. Input validation for
  ranges and required fields, visualisation, offline cache of loaded projects.
  It never computes engineering results.
- **Server (FastAPI):** versioned REST API (`/api/v1`). Thin layer over the engine.
- **Engine (`steel_engine`):** pure Python. Every result carries code edition,
  engine version, input hash and a status flag (`PASS`, `FAIL`, `WARNING`,
  `NOT_IMPLEMENTED`, `NOT_VALIDATED`).
- **Project file:** one JSON document per project (`.sdp.json`), schema
  versioned, migrated by explicit functions in `steel_engine/io/migrations.py`.

## Code editions (verified 2026-12-01)

| Standard | Edition used |
| --- | --- |
| AISC 360 | 360-22 (360-27 only in public review) |
| ASCE/SEI 7 | 7-22 with Supplements 1-3 |
| AISC 341 | 341-22 |
| AISC 303 | 303-22 |
| AWS D1.1 | D1.1:2025 |
| AISI S100 | S100-24 |
| Section data | AISC Shapes Database v16.0 |
