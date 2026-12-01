"""Seismic equivalent lateral force procedure, ASCE 7-22 Section 12.8.

Inputs SDS, SD1, S1 and TL come from the site's seismic hazard data (ASCE
Hazard Tool for US sites, or the local code where the project is located);
they are never assumed. Equations used:

* Ta = Ct hn^x (Eq. 12.8-8), Ct and x per Table 12.8-2.
* T = Ta, which Section 12.8.2 permits directly as an alternative to an
  analysis. Cu Ta (Table 12.8-1) is only the upper limit on an analysed
  period; it is reported but not used until the analysis phase.
* Method 2 of Section 12.8.1.1: Cs = SDS / (R/Ie) (Eq. 12.8-3), not more than
  SD1 / (T (R/Ie)) for T <= TL (Eq. 12.8-4) or SD1 TL / (T^2 (R/Ie)) for
  T > TL (Eq. 12.8-5), not less than max(0.044 SDS Ie, 0.01) (Eq. 12.8-6)
  and, where S1 >= 0.6, not less than 0.5 S1 / (R/Ie) (Eq. 12.8-7).
  Method 1 (Eq. 12.8-2, from the spectrum Sa) and the Section 12.8.1.3
  maximum-SDS option are not implemented.
* V = Cs W (Eq. 12.8-1); Fx = Cvx V with Cvx = wx hx^k / sum(wi hi^k)
  (Eqs. 12.8-12, 12.8-13), k = 1 for T <= 0.5 s, 2 for T >= 2.5 s, linear
  between.
* Ie per Table 1.5-2 from the risk category.

Equation numbers, tables and factors were checked against ASCE 7-22
(``SEISMIC_VERIFIED``). SDS, SD1, S1, TL and R are the user's inputs.
"""

from __future__ import annotations

import itertools
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from steel_engine.core.units import MM_PER_FOOT
from steel_engine.model.loads import LoadCase, LoadType, NodalLoad

SEISMIC_VERIFIED = True

PeriodType = Literal["steel_moment_frame", "steel_ebf_brbf", "other"]

# Table 12.8-2: Ct, x (hn in ft)
CT_X: dict[str, tuple[float, float]] = {
    "steel_moment_frame": (0.028, 0.8),
    "steel_ebf_brbf": (0.03, 0.75),
    "other": (0.02, 0.75),
}
# Table 12.8-1: (SD1, Cu); Cu interpolated, 1.4 for SD1 >= 0.4, 1.7 for SD1 <= 0.1
CU_TABLE = ((0.1, 1.7), (0.15, 1.6), (0.2, 1.5), (0.3, 1.4), (0.4, 1.4))
# Table 1.5-2 seismic importance factor by risk category
IE = {"I": 1.0, "II": 1.0, "III": 1.25, "IV": 1.5}


class SeismicInputError(ValueError):
    pass


def cu(sd1: float) -> float:
    if sd1 <= CU_TABLE[0][0]:
        return CU_TABLE[0][1]
    for (s0, c0), (s1, c1) in itertools.pairwise(CU_TABLE):
        if sd1 <= s1:
            return c0 + (c1 - c0) * (sd1 - s0) / (s1 - s0)
    return CU_TABLE[-1][1]


@dataclass(frozen=True)
class ElfResult:
    ta: float
    t: float
    t_upper: float
    cs: float
    cs_governing: str
    k: float
    ie: float


def elf_coefficient(
    *,
    sds: float,
    sd1: float,
    s1: float,
    tl: float,
    r: float,
    risk_category: str,
    hn_mm: float,
    period_type: PeriodType,
) -> ElfResult:
    if min(sds, sd1, tl, r, hn_mm) <= 0 or s1 < 0:
        raise SeismicInputError("SDS, SD1, TL, R and hn must be positive")
    ie = IE[risk_category]
    ct, x = CT_X[period_type]
    ta = ct * (hn_mm / MM_PER_FOOT) ** x
    t = ta  # Section 12.8.2: Ta used directly
    t_upper = cu(sd1) * ta
    ri = r / ie
    cs = sds / ri
    gov = "Eq. 12.8-3"
    cap = sd1 / (t * ri) if t <= tl else sd1 * tl / (t * t * ri)
    if cs > cap:
        cs, gov = cap, "Eq. 12.8-4" if t <= tl else "Eq. 12.8-5"
    floor = max(0.044 * sds * ie, 0.01)
    if cs < floor:
        cs, gov = floor, "Eq. 12.8-6"
    if s1 >= 0.6 and cs < 0.5 * s1 / ri:
        cs, gov = 0.5 * s1 / ri, "Eq. 12.8-7"
    k = 1.0 if t <= 0.5 else 2.0 if t >= 2.5 else 1.0 + (t - 0.5) / 2.0
    return ElfResult(ta, t, t_upper, cs, gov, k, ie)


def elf_case(
    case_id: str,
    direction: Literal["X", "Y"],
    node_weights: dict[int, float],
    node_heights: dict[int, float],
    result: ElfResult,
    inputs: dict[str, object],
) -> LoadCase:
    """Horizontal ELF forces at the nodes.

    ``node_weights`` (N) is the effective seismic weight lumped at each node;
    ``node_heights`` (mm) is the height above the base. Nodes at the base
    receive no force.
    """
    w_total = sum(node_weights.values())
    if w_total <= 0:
        raise SeismicInputError("Effective seismic weight W is zero")
    v = result.cs * w_total
    hk = {n: w * max(node_heights[n], 0.0) ** result.k for n, w in node_weights.items()}
    denom = sum(hk.values())
    if denom <= 0:
        raise SeismicInputError("All seismic weight is at the base")
    loads: Sequence[NodalLoad] = [
        NodalLoad(node=n, **{"fx" if direction == "X" else "fy": v * val / denom})
        for n, val in sorted(hk.items())
        if val > 0
    ]
    return LoadCase(
        id=case_id,
        name=f"Seismic ELF, {direction} direction",
        type=LoadType.SEISMIC,
        nodal_loads=list(loads),
        generated_by={
            "generator": "seismic_elf",
            "direction": direction,
            "W_N": w_total,
            "V_N": v,
            "Ta_s": result.ta,
            "T_s": result.t,
            "Cs": result.cs,
            "k": result.k,
            "Ie": result.ie,
            **inputs,
        },
        status="VALIDATED" if SEISMIC_VERIFIED else "NOT_VALIDATED",
        notes=[
            (
                f"Ta = {result.ta:.3f} s (Eq. 12.8-8); T = Ta (Section 12.8.2); "
                f"Cu Ta = {result.t_upper:.3f} s is the limit for an analysed period"
            ),
            (
                f"Cs = {result.cs:.4f} ({result.cs_governing}); V = Cs W = {v / 1000:.2f} kN "
                f"with W = {w_total / 1000:.2f} kN"
            ),
            f"Vertical distribution k = {result.k:.2f} (Eqs. 12.8-12, 12.8-13)",
        ],
    )
