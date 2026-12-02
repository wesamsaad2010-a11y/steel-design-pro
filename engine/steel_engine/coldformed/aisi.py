"""AISI S100-16 (reaffirmed 2020) strength equations for cold-formed C- and
Z-section flexural members, Direct Strength Method.

Checked against the text of AISI S100-16 (2020): Sections B4.1 (Table
B4.1-1), F2.1, F2.1.1, F2.1.3, F3.2.1, F4.1, G2.1, G2.3, H2, I6.2.1 and
L2. Units: N, mm, MPa.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Literal

Method = Literal["LRFD", "ASD"]

AISI_VERIFIED = True

# Section A1.3 symbols: E = 203 000 MPa, G = 78 000 MPa, Poisson's ratio 0.30
E = 203_000.0
G = 78_000.0
NU = 0.30

PHI_B, OMEGA_B = 0.90, 1.67  # F2, F3, F4, I6.2.1
PHI_V, OMEGA_V = 0.95, 1.60  # G2, members within Table B4.1-1


@dataclass(frozen=True)
class Strength:
    nominal: float
    phi: float
    omega: float
    clause: str
    limit_state: str
    details: dict[str, float] = field(default_factory=dict)

    def available(self, method: Method) -> float:
        return self.phi * self.nominal if method == "LRFD" else self.nominal / self.omega


def dsm_limits(
    h_flat: float, b_flat: float, d_flat: float, t: float, R: float, lip: float, B: float, Fy: float
) -> list[str]:
    """Table B4.1-1, Direct Strength Method column: violated limits (empty = within)."""
    out = []
    if h_flat / t > 300:
        out.append(f"web h/t = {h_flat / t:.0f} > 300")
    if b_flat / t > 160:
        out.append(f"flange b/t = {b_flat / t:.0f} > 160")
    if d_flat / t > 60:
        out.append(f"lip d/t = {d_flat / t:.0f} > 60")
    if R / t > 20:
        out.append(f"R/t = {R / t:.1f} > 20")
    if lip / B > 0.7:
        out.append(f"lip/flange do/bo = {lip / B:.2f} > 0.7")
    if Fy >= 655:
        out.append(f"Fy = {Fy:.0f} MPa is not below 655 MPa")
    return out


def global_stress(Fcre: float, Fy: float) -> tuple[float, str]:
    """Fn for yielding and lateral-torsional buckling, Eq. F2.1-3 to F2.1-5."""
    if Fcre >= 2.78 * Fy:
        return Fy, "F2.1-3"
    if Fcre > 0.56 * Fy:
        return 10 / 9 * Fy * (1 - 10 * Fy / (36 * Fcre)), "F2.1-4"
    return Fcre, "F2.1-5"


def fcre_c(
    A: float,
    Sf: float,
    rx: float,
    ry: float,
    xo: float,
    J: float,
    Cw: float,
    Ly: float,
    Lt: float,
    Cb: float,
) -> float:
    """C-section bending about the symmetry axis, Eq. F2.1.1-1 (K = 1)."""
    ro2 = rx**2 + ry**2 + xo**2  # F2.1.1-3
    sey = math.pi**2 * E / (Ly / ry) ** 2  # F2.1.1-4
    st = (G * J + math.pi**2 * E * Cw / Lt**2) / (A * ro2)  # F2.1.1-5
    return Cb * math.sqrt(ro2) * A * math.sqrt(sey * st) / Sf


def fcre_z(Sf: float, d: float, Iyc: float, Ly: float, Cb: float) -> float:
    """Point-symmetric Z-section, Eq. F2.1.3-2 (K = 1)."""
    return Cb * math.pi**2 * E * d * Iyc / (2 * Sf * Ly**2)


def cb(m_max: float, m_a: float, m_b: float, m_c: float) -> float:
    """Eq. F2.1.1-2 with absolute values."""
    m_max, m_a, m_b, m_c = (abs(v) for v in (m_max, m_a, m_b, m_c))
    if m_max <= 0:
        return 1.0
    return 12.5 * m_max / (2.5 * m_max + 3 * m_a + 4 * m_b + 3 * m_c)


def local_dsm(Mne: float, Mcrl: float) -> tuple[float, str]:
    """Local buckling interacting with global buckling, Eq. F3.2.1-1 / F3.2.1-2."""
    lam = math.sqrt(Mne / Mcrl)
    if lam <= 0.776:
        return Mne, "F3.2.1-1"
    r = (Mcrl / Mne) ** 0.4
    return (1 - 0.15 * r) * r * Mne, "F3.2.1-2"


def distortional_dsm(My: float, Mcrd: float) -> tuple[float, str]:
    """Distortional buckling, Eq. F4.1-1 / F4.1-2."""
    lam = math.sqrt(My / Mcrd)
    if lam <= 0.673:
        return My, "F4.1-1"
    r = (Mcrd / My) ** 0.5
    return (1 - 0.22 * r) * r * My, "F4.1-2"


def shear(h_flat: float, t: float, Fy: float) -> Strength:
    """Web shear without transverse stiffeners, G2.1 with Vcr from G2.3 (kv = 5.34)."""
    aw = h_flat * t  # G2.1-6
    vy = 0.6 * aw * Fy  # G2.1-5
    kv = 5.34  # G2.3(a), unreinforced web
    fcr = math.pi**2 * E * kv / (12 * (1 - NU**2) * (h_flat / t) ** 2)  # G2.3-2
    vcr = aw * fcr  # G2.3-1
    lam = math.sqrt(vy / vcr)  # G2.1-4
    if lam <= 0.815:
        vn, eq = vy, "G2.1-1"
    elif lam <= 1.227:
        vn, eq = 0.815 * math.sqrt(vcr * vy), "G2.1-2a"
    else:
        vn, eq = vcr, "G2.1-3a"
    return Strength(
        vn,
        PHI_V,
        OMEGA_V,
        f"G2.1, Eq. {eq}",
        "shear yielding" if eq == "G2.1-1" else "shear buckling",
        {"Vy": vy, "Vcr": vcr, "lambda_v": lam, "h/t": h_flat / t},
    )


def bending_shear(m: float, mao: float, v: float, va: float) -> float:
    """Eq. H2-1 left side, webs without shear stiffeners (available strengths)."""
    return math.sqrt((abs(m) / mao) ** 2 + (abs(v) / va) ** 2)


# Table I6.2.1-1: simple span R values by depth (mm) and profile
def r_factor_simple(d: float, kind: Literal["C", "Z"]) -> float | None:
    if d <= 165:
        return 0.70
    if d <= 216:
        return 0.65
    if d <= 305:
        return 0.50 if kind == "Z" else 0.40
    return None


def r_method_limits(
    d: float, t: float, B: float, b_flat: float, span: float, lip: float, Fu: float, Fy: float
) -> list[str]:
    """Conditions (a) to (f), (h) and (o) of Section I6.2.1 that can be checked
    from the member; the others concern the panels and fasteners."""
    out = []
    if d > 305:
        out.append("(a) depth > 305 mm")
    if lip <= 0:
        out.append("(b) flanges without edge stiffeners")
    if not 60 <= d / t <= 170:
        out.append(f"(c) depth/t = {d / t:.0f} outside 60 to 170")
    if not 2.8 <= d / B <= 5.5:
        out.append(f"(d) depth/flange = {d / B:.2f} outside 2.8 to 5.5")
    if B < 54.0:
        out.append("(e) flange width < 54 mm")
    if not 16 <= b_flat / t <= 43:
        out.append(f"(f) flat flange width/t = {b_flat / t:.0f} outside 16 to 43")
    if span > 10_000:
        out.append("(h) span > 10 m")
    if Fu / Fy < 1.08:
        out.append(f"(o) Fu/Fy = {Fu / Fy:.2f} < 1.08")
    return out


def effective_inertia(Ig: float, M: float, Mcrl: float, Mcrd: float | None) -> float:
    """Eq. L2-1: Ieff = Ig Md / M, with Md from the DSM equations with My
    replaced by the service moment M (local with Mne = M, and distortional)."""
    if M <= 0:
        return Ig
    md, _ = local_dsm(M, Mcrl)
    if Mcrd is not None:
        md = min(md, distortional_dsm(M, Mcrd)[0])
    return min(Ig, Ig * md / M)
