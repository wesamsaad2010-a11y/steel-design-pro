# Phase 7 report – Engineering drawings

Date: 2026-12-03. Branch `phase-7`.

![Drawings screen](img/phase7-drawings.png)

## Completed features

### Drawing engine (`engine/steel_engine/drawings/`)

* **One vector model, four exports.** Lines, polylines, circles and text in paper
  millimetres (`core.py`), exported to SVG, vector PDF (reportlab), DXF R2010
  (ezdxf) and PNG (the PDF rasterised by pdfium) in `render.py`.
* **Layers and line weights.** 19 layers with discipline prefix `S-`, each with
  an ISO 128 line weight (0.18–0.70 mm), a colour and a line type (continuous,
  dashed, centre). The DXF keeps the layers, line types and line weights.
* **Sheet.** A3 landscape sheet with a border, zone ticks and an original title
  block: project, client, location, drawing title, number, revision, scales,
  date, units and engineer. A notes column holds the general notes, the
  materials and the status note "For review only: not for construction until
  checked and approved by the engineer of record". No approval or stamp is
  claimed.
* **Annotation.** Aligned dimensions with oblique ticks, grid lines and
  bubbles, level markers, view titles with the scale, member marks, ruled
  tables. Dimensions are whole millimetres (SI) or feet-inches to 1/16 in.
  (US). Views use the largest standard scale that fits.

### GA drawings from the model (`ga.py`)

| No. | Drawing | Content |
| --- | --- | --- |
| GA-01 | Column and anchor rod layout | Grids (A, B, … across the width; 1, 2, … along the length), bay and span dimensions, columns drawn to their section, member marks, base plates and pedestal outlines when a base plate design is saved, support types |
| GA-02 | Roof framing plan | Rafters, struts, eave struts, roof bracing, purlin lines at the purlin design spacing, marks |
| GA-03 | Side wall elevations | Both side walls (the far wall mirrored, seen from outside), columns, eave struts, wall bracing, girt lines at the girt design spacing, levels |
| GA-04 | Typical frame section | Frame on grid 1 with section sizes, marks, slopes, span and height dimensions, levels, support symbols; lists the frames that are the same and those that differ |
| GA-05 | Member and section schedules | One mark per role, section, material and length; quantity, length, kg/m, total weight; section properties and their source. Runs onto GA-05.2, GA-05.3 … when long |

### Connection details from saved designs (`details.py`)

A detail exists only when its connection design is saved in the Connections
screen. The design is run again when the sheet is built and its status, ratio
and governing check are printed in a design data table. A sheet whose design
is FAIL or INCOMPLETE carries a "NOT FOR FABRICATION" box and a note.

| No. | Detail | Views |
| --- | --- | --- |
| CD-01 | Column base plate | Plan (plate, column, rods, pedestal, gauge, pitch, edges) and section through the rods (plate thickness, embedment hef, headed rods) |
| CD-02 | Moment end plate 4E / 4ES / 8ES | Plate elevation (bolt rows, gauge, pfo, pfi, de, pb, holes) and side view (beam, column flange, stiffeners, bolts, flange and web weld symbols, CJP where chosen) |
| CD-03 | Single-plate shear connection | Elevation (bolt line, pitch, edges, a, beam end) and plan section (plate, web, bolt, fillet welds) |
| CD-04 | Bracing gusset | Elevation (bolt group, edges, unbraced length, weld to support with length) and section |

Bolt call-outs give number, size, AISC 360-22 group and thread condition, and
the standard hole size of Table J3.3M / J3.3. Fillet welds use the standard
weld symbol (arrow side, both sides, size, length or tail).

### API and app

* `POST /api/v1/drawings/list` – the drawing list of a project document, with the
  reason for each drawing that cannot be produced.
* `POST /api/v1/drawings/render` – one drawing (or `ALL`) as `pdf`, `dxf`, `svg`
  or `png`; a sheet index for multi-sheet drawings; the file name in
  `Content-Disposition` and the sheet count in `X-Sheet-Count`.
* `GET /api/v1/health` reports the drawings module as available.
* App: **Drawings** screen from the project page. Drawing list grouped by kind,
  preview with zoom (InteractiveViewer), sheet navigation, export of the shown
  drawing as PDF, DXF, SVG or PNG, and the whole set as one PDF. English and
  Arabic. Saved connection inputs in the app's format (end plate support
  toggle, shear planes as text, no method) are mapped as the app does before a
  design request, with the project's design method.

## What is not drawn, and why

These were left out on purpose because the program does not design them; they
are noted on the sheets instead of being drawn with invented sizes:

* Column, rafter and beam **fabrication drawings** (cut lengths, copes, haunches,
  splices, cleats, hole positions along members). Lengths in the schedules are
  node to node, not cut lengths.
* Footings and foundation design; the anchor layout shows pedestals only as
  entered in the base plate design.
* Grout thickness, anchor rod projection, nuts and washers, anchor rod hole
  sizes, column-to-base-plate weld, stiffener welds, continuity plates,
  purlin and girt cleats, laps and sag rods: marked BY ENGINEER.
* The gusset outline is schematic (from the bolt group and the unbraced length
  used in the J4.4 check); the final shape and work points are by the
  engineer / detailer.

## Verification

* Drawing numbers checked against inputs in tests: grid positions, bay and
  span dimensions, purlin count (7 per 12.06 m rafter at 1.5 m), mark
  quantities (C1 = 14, C2 = 7, R1 = 14), weight per metre (A × 7850 kg/m³),
  hole radius on CD-02 (28.6 mm hole for a 1 in. bolt at 1:10), four anchor
  rods on CD-01, NOT FOR FABRICATION on a failing shear tab.
* Exports: SVG parses as XML with layer groups; the PDF has one A3 page
  (1190.6 × 841.9 pt) per sheet; the DXF re-reads in ezdxf with units mm,
  layer `S-GRID` CENTER, `S-MEMBER` lineweight 0.50 mm; PNG header.
* Sample set (2-span gable, 6 bays, bracing, purlins, all four connections):
  `sample-drawing-set.pdf`, `GA-02.dxf`, `CD-02.dxf` in the project files.

## Test results (run 2026-12-03)

| Suite | Result |
| --- | --- |
| Engine `pytest` | all passed (12 new drawing tests) |
| Backend `pytest` | all passed (3 new endpoint tests) |
| `ruff check`, `ruff format --check`, `mypy --strict engine/steel_engine` | clean |
| Flutter `analyze` | no issues |
| Flutter widget tests | all passed (2 new: list, preview, sheets, exports) |
| Contract tests against the live server | 6 passed (new: list, preview, set PDF, DXF, error message from a binary endpoint) |

## Known limitations

* DXF is written in paper millimetres at the sheet scales (one model space per
  sheet), not in model units at 1:1.
* Drawings and the reasons for unavailable drawings are in English; the app
  screen is in English and Arabic.
* GA drawings cover the frame-building geometry (and any 3D model with columns
  at grid positions). Single 2D frames give GA-04 and GA-05 only. Members are
  centre lines; column orientation assumes the depth in the frame plane.
* Only frame 1 is drawn on GA-04; differing frames are listed, not drawn.
* The PDF uses the standard Helvetica font, so symbols outside Latin-1 are
  written out (for example "phi").
* One detail per connection type (the saved design); several base plate or end
  plate types per project are not yet supported.

## Run

```bash
pip install -e "engine[dev]" -e "backend[dev]"   # adds ezdxf, reportlab, pypdfium2
cd backend && uvicorn app.main:app --port 8000
cd mobile && flutter run -d chrome   # Project > Drawings
```
