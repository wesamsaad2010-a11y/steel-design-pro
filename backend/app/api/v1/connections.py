"""Phase 6 endpoints: connection design to AISC 360-22 Chapter J, AISC Design
Guides 1 and 4 and ACI 318-19 Chapter 17."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from steel_engine.connections import chapter_j as j
from steel_engine.connections.base_plate import ANCHOR_RODS, BasePlateInput, design_base_plate
from steel_engine.connections.common import ConnectionError, ConnectionResult
from steel_engine.connections.end_plate import EndPlateInput, design_end_plate
from steel_engine.connections.gusset import GussetInput, design_gusset
from steel_engine.connections.shear_tab import ShearTabInput, design_shear_tab

router = APIRouter(prefix="/api/v1/connections", tags=["connections"])


@router.get("/catalogue")
def catalogue() -> dict[str, Any]:
    """Bolt sizes (Tables J3.1M/J3.1, J3.3M/J3.3, J3.4M/J3.4), bolt groups
    (Table J3.2) and anchor rod grades."""
    return {
        "bolts": [
            {
                "name": b.name,
                "d": b.d,
                "hole": b.hole,
                "edge_min": b.edge_min,
                "metric": b.name.startswith("M"),
            }
            for b in j.BOLT_SIZES.values()
        ],
        "bolt_groups": ["120", "144", "150", "200", "A307"],
        "anchor_rods": list(ANCHOR_RODS),
    }


def _run(fn: Any, body: Any) -> ConnectionResult:
    try:
        return fn(body)  # type: ignore[no-any-return]
    except ConnectionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None


@router.post("/shear-tab", response_model=ConnectionResult)
def shear_tab(body: ShearTabInput) -> ConnectionResult:
    return _run(design_shear_tab, body)


@router.post("/gusset", response_model=ConnectionResult)
def gusset(body: GussetInput) -> ConnectionResult:
    return _run(design_gusset, body)


@router.post("/base-plate", response_model=ConnectionResult)
def base_plate(body: BasePlateInput) -> ConnectionResult:
    return _run(design_base_plate, body)


@router.post("/end-plate", response_model=ConnectionResult)
def end_plate(body: EndPlateInput) -> ConnectionResult:
    return _run(design_end_plate, body)
