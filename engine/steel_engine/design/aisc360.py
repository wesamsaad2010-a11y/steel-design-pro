"""AISC 360-22 available strengths of members (Chapters B, D, E, F, G, H).

Units: N, mm, MPa. Every function returns the nominal strength with its
resistance and safety factors, the clause and the intermediate values, so a
result can be traced by hand.

Scope: I-shaped members with equal flanges (rolled W, M, S, HP, European IPE,
HE and welded built-up I with equal flanges), bent about either axis, in
tension, compression, flexure, shear and combinations. For other shapes only
tension yielding (Section D2(a)) is computed; the rest is reported as not
implemented, never approximated.

Not covered here (stated in the results): tensile rupture on the net section
(needs the connection, Phase 6), torsion (Chapter H3), webs with transverse
stiffeners or tension field action, singly symmetric and tapered members.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Literal

from steel_engine.sections.properties import SectionProperties

Method = Literal["LRFD", "ASD"]

# Every equation, limit and factor in this module was checked against the text
# of ANSI/AISC 360-22 (August 1, 2022) on 2026-12-02: B4.1 (Tables B4.1a and
# B4.1b), C2, D2, E1, E3, E4(a), E7 (Table E7.1), F1 to F6, F13.2, G1, G2.1,
# G2.2 (Cv2), G6 and H1. See docs/phases/phase-5-report.md.
AISC360_VERIFIED = True

# Rolled I-shape families (AISC database and the European catalogue)
I_SHAPES = {"W", "M", "S", "HP", "IPE", "HE", "HD", "HL", "HP_EN", "UB", "UC"}


class DesignNotSupported(ValueError):
    """The member's shape or configuration is outside the implemented scope."""


@dataclass(frozen=True)
class Strength:
    nominal: float  # Rn (N or N mm)
    phi: float
    omega: float
    clause: str
    limit_state: str
    details: dict[str, float] = field(default_factory=dict)
    notes: tuple[str, ...] = ()

    def available(self, method: Method) -> float:
        return self.phi * self.nominal if method == "LRFD" else self.nominal / self.omega


@dataclass(frozen=True)
class ISection:
    """Doubly symmetric I-section data used by the design equations."""

    designation: str
    rolled: bool
    A: float
    d: float
    bf: float
    tf: float
    tw: float
    h: float  # web clear height for slenderness
    Ix: float
    Iy: float
    Sx: float
    Sy: float
    Zx: float
    Zy: float
    rx: float
    ry: float
    J: float
    Cw: float
    h_assumed: bool = False  # h taken as d - 2 tf (no tabulated value)

    @property
    def ho(self) -> float:
        """Distance between flange centroids."""
        return self.d - self.tf

    @property
    def flange_ratio(self) -> float:
        return self.bf / (2 * self.tf)

    @property
    def web_ratio(self) -> float:
        return self.h / self.tw


def i_section(props: SectionProperties) -> ISection:
    """I-section data from section properties, or DesignNotSupported."""
    shape = props.shape_type.upper()
    rolled = shape != "BUILT_UP_I"
    if shape not in I_SHAPES and shape != "BUILT_UP_I":
        raise DesignNotSupported(
            f"{props.designation}: AISC member design is implemented for I-shapes only "
            f"(shape type {props.shape_type})"
        )
    if None in (props.d, props.bf, props.tf, props.tw, props.Cw):
        raise DesignNotSupported(f"{props.designation}: section dimensions are incomplete")
    assert props.d and props.bf and props.tf and props.tw and props.Cw is not None
    if props.Sx_top and props.Sx_bot and abs(props.Sx_top - props.Sx_bot) > 1e-3 * props.Sx_top:
        raise DesignNotSupported(
            f"{props.designation}: singly symmetric I-sections (unequal flanges) are not "
            "implemented yet"
        )
    h = props.h
    assumed = h is None
    if h is None:
        h = props.d - 2 * props.tf
    return ISection(
        designation=props.designation,
        rolled=rolled,
        A=props.A,
        d=props.d,
        bf=props.bf,
        tf=props.tf,
        tw=props.tw,
        h=h,
        Ix=props.Ix,
        Iy=props.Iy,
        Sx=props.Sx,
        Sy=props.Sy,
        Zx=props.Zx,
        Zy=props.Zy,
        rx=props.rx,
        ry=props.ry,
        J=props.J,
        Cw=props.Cw,
        h_assumed=assumed,
    )


# --------------------------------------------------------------- Chapter B4


def kc(s: ISection) -> float:
    """kc = 4 / sqrt(h/tw), 0.35 <= kc <= 0.76 (Table B4.1, note [a])."""
    return min(max(4 / math.sqrt(s.web_ratio), 0.35), 0.76)


@dataclass(frozen=True)
class Slenderness:
    ratio: float
    lambda_p: float | None
    lambda_r: float
    case: str

    @property
    def cls(self) -> str:
        if self.lambda_p is not None and self.ratio <= self.lambda_p:
            return "compact"
        return "noncompact" if self.ratio <= self.lambda_r else "slender"

    @property
    def slender_in_compression(self) -> bool:
        return self.ratio > self.lambda_r


def flange_compression(s: ISection, E: float, Fy: float) -> Slenderness:
    """Flanges of I-shapes in axial compression, Table B4.1a case 1 or 2."""
    if s.rolled:
        return Slenderness(s.flange_ratio, None, 0.56 * math.sqrt(E / Fy), "B4.1a case 1")
    return Slenderness(s.flange_ratio, None, 0.64 * math.sqrt(kc(s) * E / Fy), "B4.1a case 2")


def web_compression(s: ISection, E: float, Fy: float) -> Slenderness:
    """Web of a doubly symmetric I-shape in axial compression, Table B4.1a case 5."""
    return Slenderness(s.web_ratio, None, 1.49 * math.sqrt(E / Fy), "B4.1a case 5")


def flange_flexure(s: ISection, E: float, Fy: float) -> Slenderness:
    """Flanges of I-shapes in flexure, Table B4.1b case 10 (rolled) or 11 (built-up)."""
    lp = 0.38 * math.sqrt(E / Fy)
    if s.rolled:
        return Slenderness(s.flange_ratio, lp, 1.0 * math.sqrt(E / Fy), "B4.1b case 10")
    fl = 0.7 * Fy  # doubly symmetric: Sxt / Sxc = 1 >= 0.7 (F4.2)
    return Slenderness(s.flange_ratio, lp, 0.95 * math.sqrt(kc(s) * E / fl), "B4.1b case 11")


def web_flexure(s: ISection, E: float, Fy: float) -> Slenderness:
    """Web of a doubly symmetric I-shape in flexure, Table B4.1b case 15."""
    return Slenderness(
        s.web_ratio, 3.76 * math.sqrt(E / Fy), 5.70 * math.sqrt(E / Fy), "B4.1b case 15"
    )


# ---------------------------------------------------------------- Chapter D

PHI_T, OMEGA_T = 0.90, 1.67


def tension_yielding(A: float, Fy: float) -> Strength:
    """Tensile yielding in the gross section, Pn = Fy Ag (D2-1)."""
    return Strength(
        Fy * A,
        PHI_T,
        OMEGA_T,
        "D2(a), Eq. D2-1",
        "tensile yielding",
        {"Fy": Fy, "Ag": A},
        ("Tensile rupture in the net section (D2(b)) is checked with the connection",),
    )


# ---------------------------------------------------------------- Chapter E

PHI_C, OMEGA_C = 0.90, 1.67

# Table E7.1 imperfection adjustment factors
_E7_STIFFENED = (0.18, 1.31)  # case (a): stiffened elements except walls of HSS
_E7_OTHER = (0.22, 1.49)  # case (c): all other elements


def critical_stress(Fy: float, Fe: float) -> tuple[float, str]:
    """Nominal stress Fn from Eq. E3-2 or E3-3 (called Fcr before AISC 360-22)."""
    if Fy / Fe <= 2.25:
        return 0.658 ** (Fy / Fe) * Fy, "E3-2"
    return 0.877 * Fe, "E3-3"


def _effective_width(
    b: float, ratio: float, lambda_r: float, Fy: float, Fcr: float, c: tuple[float, float]
) -> float:
    """Effective width be of a slender element, Eq. E7-2 / E7-3 (with E7-5)."""
    if ratio <= lambda_r * math.sqrt(Fy / Fcr):
        return b
    c1, c2 = c
    fel = (c2 * lambda_r / ratio) ** 2 * Fy  # E7-5
    # at the limit the expression is 1.0007 b (rounded c1, c2): never more than b
    return min(b, b * (1 - c1 * math.sqrt(fel / Fcr)) * math.sqrt(fel / Fcr))


def compression(
    s: ISection, E: float, G: float, Fy: float, Lcx: float, Lcy: float, Lcz: float
) -> Strength:
    """Compressive strength of a doubly symmetric I-member.

    Flexural buckling about both axes (E3), torsional buckling (E4, Eq. E4-2)
    and local buckling of slender elements by effective area (E7).
    """
    fe_x = math.pi**2 * E / (Lcx / s.rx) ** 2 if Lcx > 0 else math.inf  # E3-4
    fe_y = math.pi**2 * E / (Lcy / s.ry) ** 2 if Lcy > 0 else math.inf
    fe_z = (
        (math.pi**2 * E * s.Cw / Lcz**2 + G * s.J) / (s.Ix + s.Iy) if Lcz > 0 else math.inf
    )  # E4-2
    fe = min(fe_x, fe_y, fe_z)
    mode = {fe_x: "flexural buckling (x-x)", fe_y: "flexural buckling (y-y)"}.get(
        fe, "torsional buckling"
    )
    if math.isinf(fe):
        fcr, eq = Fy, "yielding"
    else:
        fcr, eq = critical_stress(Fy, fe)
    fl = flange_compression(s, E, Fy)
    wb = web_compression(s, E, Fy)
    ae = s.A
    notes: list[str] = []
    if fl.slender_in_compression:
        b = s.bf / 2
        be = _effective_width(b, fl.ratio, fl.lambda_r, Fy, fcr, _E7_OTHER)
        ae -= 4 * (b - be) * s.tf
    if wb.slender_in_compression:
        be = _effective_width(s.h, wb.ratio, wb.lambda_r, Fy, fcr, _E7_STIFFENED)
        ae -= (s.h - be) * s.tw
    slender = fl.slender_in_compression or wb.slender_in_compression
    torsional = mode == "torsional buckling"
    clause = ("E4, Eq. E4-2; " if torsional else "E3, ") + f"Eq. {eq}"
    if slender:
        clause = f"E7, Eq. E7-1 (slender elements); Fn: {clause}"
    for name, lc, r in (("x-x", Lcx, s.rx), ("y-y", Lcy, s.ry)):
        if lc / r > 200:
            notes.append(f"Lc/r about {name} = {lc / r:.0f} exceeds 200 (E2 user note)")
    return Strength(
        fcr * ae,
        PHI_C,
        OMEGA_C,
        clause,
        mode,
        {
            "Lcx/rx": Lcx / s.rx,
            "Lcy/ry": Lcy / s.ry,
            "Fe": fe,
            "Fn": fcr,
            "Ag": s.A,
            "Ae": ae,
            "bf/2tf": fl.ratio,
            "lambda_r_flange": fl.lambda_r,
            "h/tw": wb.ratio,
            "lambda_r_web": wb.lambda_r,
        },
        tuple(notes),
    )


# ---------------------------------------------------------------- Chapter F

PHI_B, OMEGA_B = 0.90, 1.67


def cb(m_max: float, m_a: float, m_b: float, m_c: float) -> float:
    """Lateral-torsional buckling modification factor, Eq. F1-1 (absolute values)."""
    m_max, m_a, m_b, m_c = abs(m_max), abs(m_a), abs(m_b), abs(m_c)
    if m_max <= 0:
        return 1.0
    return 12.5 * m_max / (2.5 * m_max + 3 * m_a + 4 * m_b + 3 * m_c)


def rts(s: ISection) -> float:
    """Effective radius of gyration, Eq. F2-7: rts^2 = sqrt(Iy Cw) / Sx."""
    return math.sqrt(math.sqrt(s.Iy * s.Cw) / s.Sx)


def _f2_ltb(
    s: ISection, E: float, Fy: float, Lb: float, Cb: float, Mp: float
) -> tuple[float, str, dict[str, float]]:
    lp = 1.76 * s.ry * math.sqrt(E / Fy)  # F2-5
    r_ts = rts(s)
    jc = s.J * 1.0 / (s.Sx * s.ho)  # c = 1 for doubly symmetric I (F2-8a)
    lr = (
        1.95 * r_ts * E / (0.7 * Fy) * math.sqrt(jc + math.sqrt(jc**2 + 6.76 * (0.7 * Fy / E) ** 2))
    )  # F2-6
    det = {"Lb": Lb, "Lp": lp, "Lr": lr, "Cb": Cb, "rts": r_ts}
    if Lb <= lp:
        return Mp, "F2.2(a): Lb <= Lp, no LTB", det
    if Lb <= lr:
        mn = Cb * (Mp - (Mp - 0.7 * Fy * s.Sx) * (Lb - lp) / (lr - lp))  # F2-2
        return min(mn, Mp), "F2-2", det
    fcr = Cb * math.pi**2 * E / (Lb / r_ts) ** 2 * math.sqrt(1 + 0.078 * jc * (Lb / r_ts) ** 2)
    det["Fcr"] = fcr
    return min(fcr * s.Sx, Mp), "F2-3, F2-4", det  # F2-3


def flexure_major(s: ISection, E: float, Fy: float, Lb: float, Cb: float) -> Strength:
    """Major-axis flexural strength of a doubly symmetric I-member (F2 to F5)."""
    fl = flange_flexure(s, E, Fy)
    wb = web_flexure(s, E, Fy)
    base = {
        "bf/2tf": fl.ratio,
        "lambda_pf": fl.lambda_p or 0.0,
        "lambda_rf": fl.lambda_r,
        "h/tw": wb.ratio,
        "lambda_pw": wb.lambda_p or 0.0,
        "lambda_rw": wb.lambda_r,
    }
    if wb.cls == "compact":
        mp = Fy * s.Zx  # F2-1
        ltb, eq, det = _f2_ltb(s, E, Fy, Lb, Cb, mp)
        cands = [(mp, "yielding", "F2-1"), (ltb, "lateral-torsional buckling", eq)]
        section = "F2" if fl.cls == "compact" else "F3"
        if fl.cls == "noncompact":
            mn = mp - (mp - 0.7 * Fy * s.Sx) * (fl.ratio - fl.lambda_p) / (  # type: ignore[operator]
                fl.lambda_r - fl.lambda_p  # type: ignore[operator]
            )  # F3-1
            cands.append((mn, "flange local buckling", "F3-1"))
        elif fl.cls == "slender":
            mn = 0.9 * E * kc(s) * s.Sx / fl.ratio**2  # F3-2
            cands.append((mn, "flange local buckling", "F3-2"))
        mn, state, eq = min(cands, key=lambda c: c[0])
        return Strength(
            mn, PHI_B, OMEGA_B, f"{section}, Eq. {eq}", state, {**base, **det, "Mp": mp}
        )
    if wb.cls == "noncompact":
        return _f4(s, E, Fy, Lb, Cb, fl, wb, base)
    return _f5(s, E, Fy, Lb, Cb, fl, wb, base)


def _rt(s: ISection) -> tuple[float, float]:
    aw = s.h * s.tw / (s.bf * s.tf)  # F4-12 (hc = h for doubly symmetric)
    return s.bf / math.sqrt(12 * (1 + aw / 6)), aw  # F4-11


def _f4(
    s: ISection,
    E: float,
    Fy: float,
    Lb: float,
    Cb: float,
    fl: Slenderness,
    wb: Slenderness,
    base: dict[str, float],
) -> Strength:
    """F4: compact or noncompact webs (here noncompact), doubly symmetric."""
    myc = Fy * s.Sx
    mp = min(Fy * s.Zx, 1.6 * Fy * s.Sx)
    iyc_ratio = 0.5  # Iyc / Iy for equal flanges
    if iyc_ratio > 0.23:
        lpw, lrw = wb.lambda_p or 0.0, wb.lambda_r
        rpc = (
            mp / myc
            if wb.ratio <= lpw
            else min(mp / myc - (mp / myc - 1) * (wb.ratio - lpw) / (lrw - lpw), mp / myc)
        )  # F4-9a / F4-9b
    else:
        rpc = 1.0
    fl_stress = 0.7 * Fy  # F4-6a, Sxt/Sxc = 1
    rt, aw = _rt(s)
    lp = 1.1 * rt * math.sqrt(E / Fy)  # F4-7
    jr = s.J / (s.Sx * s.ho)
    lr = (
        1.95 * rt * E / fl_stress * math.sqrt(jr + math.sqrt(jr**2 + 6.76 * (fl_stress / E) ** 2))
    )  # F4-8
    yield_mn = rpc * myc  # F4-1
    cands = [(yield_mn, "compression flange yielding", "F4-1")]
    det = {"Rpc": rpc, "Myc": myc, "rt": rt, "aw": aw, "Lb": Lb, "Lp": lp, "Lr": lr, "Cb": Cb}
    if Lb > lp:
        if Lb <= lr:
            mn = Cb * (yield_mn - (yield_mn - fl_stress * s.Sx) * (Lb - lp) / (lr - lp))  # F4-2
            cands.append((min(mn, yield_mn), "lateral-torsional buckling", "F4-2"))
        else:
            fcr = Cb * math.pi**2 * E / (Lb / rt) ** 2 * math.sqrt(1 + 0.078 * jr * (Lb / rt) ** 2)
            det["Fcr"] = fcr
            cands.append((min(fcr * s.Sx, yield_mn), "lateral-torsional buckling", "F4-3, F4-5"))
    if fl.cls == "noncompact":
        mn = yield_mn - (yield_mn - fl_stress * s.Sx) * (fl.ratio - fl.lambda_p) / (  # type: ignore[operator]
            fl.lambda_r - fl.lambda_p  # type: ignore[operator]
        )  # F4-13
        cands.append((mn, "flange local buckling", "F4-13"))
    elif fl.cls == "slender":
        cands.append((0.9 * E * kc(s) * s.Sx / fl.ratio**2, "flange local buckling", "F4-14"))
    mn, state, eq = min(cands, key=lambda c: c[0])
    return Strength(mn, PHI_B, OMEGA_B, f"F4, Eq. {eq}", state, {**base, **det, "Mp": mp})


def _f5(
    s: ISection,
    E: float,
    Fy: float,
    Lb: float,
    Cb: float,
    fl: Slenderness,
    wb: Slenderness,
    base: dict[str, float],
) -> Strength:
    """F5: slender webs, doubly symmetric, no transverse stiffeners."""
    notes: list[str] = []
    rt, aw = _rt(s)
    aw = min(aw, 10.0)
    rpg = min(1 - aw / (1200 + 300 * aw) * (wb.ratio - 5.7 * math.sqrt(E / Fy)), 1.0)  # F5-6
    limit = 0.40 * E / Fy  # F13-4, unstiffened webs (a/h > 1.5)
    if wb.ratio > limit:
        notes.append(
            f"h/tw = {wb.ratio:.0f} exceeds 0.40E/Fy = {limit:.0f} (F13.2(b)) for webs "
            "without transverse stiffeners"
        )
    if wb.ratio > 260:
        notes.append(f"h/tw = {wb.ratio:.0f} exceeds 260 for unstiffened girders (F13.2)")
    if _rt(s)[1] > 10:
        notes.append(f"aw = {_rt(s)[1]:.1f} exceeds 10 (F13.2)")
    lp = 1.1 * rt * math.sqrt(E / Fy)  # F4-7 (F5.2)
    lr = math.pi * rt * math.sqrt(E / (0.7 * Fy))  # F5-5
    if Lb <= lp:
        fcr_ltb = Fy
        eq_ltb = "F5.2(a): Lb <= Lp, no LTB"
    elif Lb <= lr:
        fcr_ltb = min(Cb * (Fy - 0.3 * Fy * (Lb - lp) / (lr - lp)), Fy)  # F5-3
        eq_ltb = "F5-2, F5-3"
    else:
        fcr_ltb = min(Cb * math.pi**2 * E / (Lb / rt) ** 2, Fy)  # F5-4
        eq_ltb = "F5-2, F5-4"
    cands = [
        (rpg * Fy * s.Sx, "compression flange yielding", "F5-1"),
        (rpg * fcr_ltb * s.Sx, "lateral-torsional buckling", eq_ltb),
    ]
    if fl.cls == "noncompact":
        fcr = Fy - 0.3 * Fy * (fl.ratio - fl.lambda_p) / (fl.lambda_r - fl.lambda_p)  # type: ignore[operator]
        cands.append((rpg * fcr * s.Sx, "flange local buckling", "F5-7, F5-8"))
    elif fl.cls == "slender":
        fcr = 0.9 * E * kc(s) / fl.ratio**2  # F5-9
        cands.append((rpg * fcr * s.Sx, "flange local buckling", "F5-7, F5-9"))
    mn, state, eq = min(cands, key=lambda c: c[0])
    return Strength(
        mn,
        PHI_B,
        OMEGA_B,
        f"F5, Eq. {eq}",
        state,
        {**base, "Rpg": rpg, "aw": aw, "rt": rt, "Lb": Lb, "Lp": lp, "Lr": lr, "Cb": Cb},
        tuple(notes),
    )


def flexure_minor(s: ISection, E: float, Fy: float) -> Strength:
    """Minor-axis flexural strength of an I-member, Section F6."""
    fl = flange_flexure(s, E, Fy)
    mp = min(Fy * s.Zy, 1.6 * Fy * s.Sy)  # F6-1
    cands = [(mp, "yielding", "F6-1")]
    lp = 0.38 * math.sqrt(E / Fy)
    lr = 1.0 * math.sqrt(E / Fy)
    if lp < fl.ratio <= lr:
        mn = mp - (mp - 0.7 * Fy * s.Sy) * (fl.ratio - lp) / (lr - lp)  # F6-2
        cands.append((mn, "flange local buckling", "F6-2"))
    elif fl.ratio > lr:
        fcr = 0.70 * E / fl.ratio**2  # F6-4
        cands.append((fcr * s.Sy, "flange local buckling", "F6-3, F6-4"))
    mn, state, eq = min(cands, key=lambda c: c[0])
    return Strength(mn, PHI_B, OMEGA_B, f"F6, Eq. {eq}", state, {"bf/2tf": fl.ratio, "Mp": mp})


# ---------------------------------------------------------------- Chapter G


def _cv(ratio: float, kv: float, E: float, Fy: float) -> float:
    """Web shear strength coefficient Cv1 without tension field action (G2-3, G2-4)."""
    lim = 1.10 * math.sqrt(kv * E / Fy)
    return 1.0 if ratio <= lim else lim / ratio


def shear_major(s: ISection, E: float, Fy: float) -> Strength:
    """Shear in the web, Section G2.1 (no transverse stiffeners, kv = 5.34)."""
    aw = s.d * s.tw
    kv = 5.34  # G2.1(b)(2)(i), webs without transverse stiffeners
    if s.rolled and s.web_ratio <= 2.24 * math.sqrt(E / Fy):
        phi, omega, cv1, clause = 1.00, 1.50, 1.0, "G2.1(a), Eq. G2-1"
    else:
        phi, omega = 0.90, 1.67
        cv1 = _cv(s.web_ratio, kv, E, Fy)
        clause = "G2.1(b), Eq. G2-1 with " + ("G2-3" if cv1 == 1.0 else "G2-4")
    return Strength(
        0.6 * Fy * aw * cv1,
        phi,
        omega,
        clause,
        "shear yielding" if cv1 == 1.0 else "shear buckling",
        {"Aw": aw, "h/tw": s.web_ratio, "kv": kv, "Cv1": cv1},
    )


def _cv2(ratio: float, kv: float, E: float, Fy: float) -> float:
    """Web shear buckling coefficient Cv2, Eq. G2-9 to G2-11."""
    if ratio <= 1.10 * math.sqrt(kv * E / Fy):
        return 1.0  # G2-9
    if ratio <= 1.37 * math.sqrt(kv * E / Fy):
        return 1.10 * math.sqrt(kv * E / Fy) / ratio  # G2-10
    return 1.51 * kv * E / (ratio**2 * Fy)  # G2-11


def shear_minor(s: ISection, E: float, Fy: float) -> Strength:
    """Weak-axis shear in the flanges, Section G6 (Cv2 of G2.2 with h/tw = bf/2tf,
    kv = 1.2), summed over both flanges."""
    cv2 = _cv2(s.flange_ratio, 1.2, E, Fy)
    return Strength(
        2 * 0.6 * Fy * s.bf * s.tf * cv2,
        0.90,
        1.67,
        "G6, Eq. G6-1 (both flanges)",
        "shear yielding" if cv2 == 1.0 else "shear buckling",
        {"bf": s.bf, "tf": s.tf, "Cv2": cv2},
    )


# ---------------------------------------------------------------- Chapter H


def interaction(
    pr: float, pc: float, mrx: float, mcx: float, mry: float, mcy: float
) -> tuple[float, str]:
    """Combined axial force and flexure, Eq. H1-1a / H1-1b (absolute values)."""
    p = abs(pr) / pc if pc > 0 else math.inf
    m = (abs(mrx) / mcx if mcx > 0 else math.inf) + (abs(mry) / mcy if mcy > 0 else math.inf)
    if p >= 0.2:
        return p + 8 / 9 * m, "H1-1a"
    return p / 2 + m, "H1-1b"
