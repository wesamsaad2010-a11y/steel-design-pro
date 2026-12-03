"""AISC 360-22 Chapter J limit states for connections. Units: N, mm, MPa.

Read against the text of AISC 360-22: Sections B4.3b, J2.2b, J2.4 (Table
J2.5), J3.3 to J3.11 (Tables J3.1M, J3.2, J3.3M, J3.4M), J4.1 to J4.4, J7,
J8 and J10.1 to J10.6. Each function returns the nominal strength with its
phi and Omega so that LRFD and ASD use the same code path.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Literal

from steel_engine.core.units import MM_PER_INCH, MPA_PER_KSI

Method = Literal["LRFD", "ASD"]
BoltGroup = Literal["A307", "120", "144", "150", "200"]

CHAPTER_J_VERIFIED = True
E = 29_000 * MPA_PER_KSI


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


# ---------------------------------------------------------------- bolts


@dataclass(frozen=True)
class BoltSize:
    name: str
    d: float  # nominal diameter, mm
    hole: float  # standard hole, Table J3.3 / J3.3M, mm
    edge_min: float  # Table J3.4 / J3.4M, mm
    tb_120: float | None  # minimum pretension, Table J3.1 / J3.1M, N
    tb_150: float | None


def _in(x: float) -> float:
    return x * MM_PER_INCH


_KIP = 4448.2216152605

# Table J3.3M standard holes, J3.4M edge distances, J3.1M pretensions (kN)
METRIC_BOLTS: tuple[BoltSize, ...] = tuple(
    BoltSize(f"M{d}", float(d), float(h), float(e), t1 * 1e3, t2 * 1e3)
    for d, h, e, t1, t2 in (
        (12, 14, 18, 49, 61),
        (16, 18, 22, 91, 114),
        (20, 22, 26, 142, 179),
        (22, 24, 28, 176, 221),
        (24, 27, 30, 205, 257),
        (27, 30, 34, 267, 334),
        (30, 33, 38, 326, 408),
        (36, 39, 46, 475, 595),
    )
)
# Table J3.3 standard holes, J3.4 edge distances, J3.1 pretensions (kips)
INCH_BOLTS: tuple[BoltSize, ...] = tuple(
    BoltSize(name, _in(d), _in(h), _in(e), t1 * _KIP, t2 * _KIP)
    for name, d, h, e, t1, t2 in (
        ('1/2"', 0.5, 9 / 16, 0.75, 12, 15),
        ('5/8"', 0.625, 11 / 16, 0.875, 19, 24),
        ('3/4"', 0.75, 13 / 16, 1.0, 28, 35),
        ('7/8"', 0.875, 15 / 16, 1.125, 39, 49),
        ('1"', 1.0, 1.125, 1.25, 51, 64),
        ('1-1/8"', 1.125, 1.25, 1.5, 64, 80),
        ('1-1/4"', 1.25, 1.375, 1.625, 81, 102),
    )
)
BOLT_SIZES = {b.name: b for b in METRIC_BOLTS + INCH_BOLTS}

# Table J3.2: Fnt, Fnv (threads included N), Fnv (threads excluded X), ksi
_TABLE_J3_2: dict[str, tuple[float, float, float]] = {
    "A307": (45, 27, 27),
    "120": (90, 54, 68),
    "144": (108, 65, 81),
    "150": (113, 68, 84),
    "200": (150, 90, 113),
}


def bolt_stresses(group: str, threads_excluded: bool) -> tuple[float, float]:
    """Fnt and Fnv in MPa from Table J3.2."""
    fnt, fnv_n, fnv_x = _TABLE_J3_2[group]
    return fnt * MPA_PER_KSI, (fnv_x if threads_excluded else fnv_n) * MPA_PER_KSI


def threaded_part_stresses(fu: float, threads_excluded: bool = False) -> tuple[float, float]:
    """Table J3.2, threaded parts (anchor rods): Fnt = 0.75Fu, Fnv = 0.450Fu or 0.563Fu."""
    return 0.75 * fu, (0.563 if threads_excluded else 0.450) * fu


def bolt_area(d: float) -> float:
    return math.pi * d**2 / 4


def bolt_shear(d: float, fnv: float, planes: int = 1, long_joint: bool = False) -> Strength:
    """Eq. J3-1 in shear. Table J3.2 note [c]: Fnv x 0.833 for end-loaded
    patterns longer than 950 mm."""
    f = fnv * (0.833 if long_joint else 1.0)
    return Strength(
        f * bolt_area(d) * planes,
        0.75,
        2.00,
        "J3.7, Eq. J3-1",
        "bolt shear rupture",
        {"Fnv": f, "Ab": bolt_area(d), "planes": planes},
    )


def bolt_tension(d: float, fnt: float) -> Strength:
    return Strength(
        fnt * bolt_area(d),
        0.75,
        2.00,
        "J3.7, Eq. J3-1",
        "bolt tension rupture",
        {"Fnt": fnt, "Ab": bolt_area(d)},
    )


def bolt_tension_with_shear(
    d: float, fnt: float, fnv: float, frv: float, method: Method
) -> Strength:
    """Eq. J3-2 with F'nt from J3-3a (LRFD) or J3-3b (ASD)."""
    if method == "LRFD":
        fnt_mod = 1.3 * fnt - fnt / (0.75 * fnv) * frv
        eq = "J3-3a"
    else:
        fnt_mod = 1.3 * fnt - 2.00 * fnt / fnv * frv
        eq = "J3-3b"
    fnt_mod = max(0.0, min(fnt, fnt_mod))
    return Strength(
        fnt_mod * bolt_area(d),
        0.75,
        2.00,
        f"J3.8, Eq. J3-2, {eq}",
        "bolt tension rupture with shear",
        {"F'nt": fnt_mod, "frv": frv},
    )


HoleType = Literal[
    "standard", "short_slot_transverse", "oversized", "short_slot_parallel", "long_slot"
]


def slip_resistance(
    tb: float,
    hole: HoleType = "standard",
    surface: Literal["A", "B"] = "A",
    planes: int = 1,
    fillers: int = 0,
    tension: float = 0.0,
    bolts_in_tension: int = 1,
    method: Method = "LRFD",
) -> Strength:
    """Eq. J3-4, reduced by ksc of Eq. J3-5a / J3-5b for applied tension."""
    mu = 0.30 if surface == "A" else 0.50
    du = 1.13
    hf = 1.0 if fillers <= 1 else 0.85
    if hole in ("standard", "short_slot_transverse"):
        phi, omega = 1.00, 1.50
    elif hole in ("oversized", "short_slot_parallel"):
        phi, omega = 0.85, 1.76
    else:
        phi, omega = 0.70, 2.14
    denom = du * tb * bolts_in_tension
    if method == "LRFD":
        ksc = max(0.0, 1 - tension / denom)
    else:
        ksc = max(0.0, 1 - 1.5 * tension / denom)
    rn = mu * du * hf * tb * planes * ksc
    return Strength(
        rn,
        phi,
        omega,
        "J3.9, Eq. J3-4" + (", J3.10 ksc" if tension > 0 else ""),
        "slip",
        {"mu": mu, "Du": du, "hf": hf, "Tb": tb, "ns": planes, "ksc": ksc},
    )


def bearing_tearout(
    d: float, t: float, fu: float, lc: float, deformation: bool = True, long_slot_perp: bool = False
) -> Strength:
    """J3.11a: lesser of bearing (J3-6a/b/e) and tearout (J3-6c/d/f) at one bolt."""
    if long_slot_perp:
        b, eb, tr, et = 2.0, "J3-6e", 1.0, "J3-6f"
    elif deformation:
        b, eb, tr, et = 2.4, "J3-6a", 1.2, "J3-6c"
    else:
        b, eb, tr, et = 3.0, "J3-6b", 1.5, "J3-6d"
    rb = b * d * t * fu
    rt = tr * max(lc, 0.0) * t * fu
    if rt < rb:
        return Strength(rt, 0.75, 2.00, f"J3.11a, Eq. {et}", "tearout", {"lc": lc, "t": t})
    return Strength(rb, 0.75, 2.00, f"J3.11a, Eq. {eb}", "bearing", {"lc": lc, "t": t})


def net_hole_width(hole: float) -> float:
    """B4.3b: hole width for net area is 2 mm (1/16 in.) larger than nominal."""
    return hole + 2.0


def detailing(
    d: float, hole: float, spacing: float, edges: dict[str, float], t: float, bolt: BoltSize
) -> list[str]:
    """J3.4 minimum spacing, J3.5 minimum edge distance (Table J3.4/J3.4M,
    standard holes), J3.6 maximum edge distance. Returns violations."""
    out = []
    if spacing > 0 and spacing < 8 / 3 * d:
        out.append(f"J3.4: spacing {spacing:.0f} mm < 2-2/3 d = {8 / 3 * d:.0f} mm")
    if spacing > 0 and spacing - hole < d:
        out.append(f"J3.4: clear distance between holes {spacing - hole:.0f} mm < d")
    for name, e in edges.items():
        if e < bolt.edge_min:
            out.append(
                f"J3.5: {name} edge distance {e:.0f} mm < {bolt.edge_min:.0f} mm (Table J3.4)"
            )
        if e > min(12 * t, 150.0):
            out.append(f"J3.6: {name} edge distance {e:.0f} mm > min(12t, 150 mm)")
    return out


# ---------------------------------------------------------------- welds

FEXX_E70 = 70 * MPA_PER_KSI  # 482.6 MPa


def fillet_min_size(t_thinner: float) -> float:
    """Table J2.4 (mm): minimum fillet leg by the thinner part joined."""
    if t_thinner <= 6:
        return 3.0
    if t_thinner <= 13:
        return 5.0
    if t_thinner <= 19:
        return 6.0
    return 8.0


def fillet_max_size(t_edge: float) -> float:
    """J2.2b(b): along an edge of material t: t if t < 6 mm, else t - 2 mm."""
    return t_edge if t_edge < 6 else t_edge - 2.0


def fillet_strength(w: float, length: float, fexx: float, theta_deg: float = 0.0) -> Strength:
    """Eq. J2-4 with Table J2.5 (Fnw = 0.60 FEXX, phi 0.75, Omega 2.00),
    effective throat 0.707w, kds from J2-5 (theta = 0 gives 1.0) and the
    effective length of J2.2b(d) for end-loaded welds."""
    le = length
    if length > 300 * w:
        le = 180 * w
    elif length > 100 * w:
        le = length * min(1.0, 1.2 - 0.002 * length / w)
    kds = 1.0 + 0.50 * math.sin(math.radians(theta_deg)) ** 1.5
    awe = 0.707 * w * le
    return Strength(
        0.60 * fexx * awe * kds,
        0.75,
        2.00,
        "J2.4, Eq. J2-4" + (", J2-5" if theta_deg else ""),
        "weld rupture",
        {"Fnw": 0.60 * fexx, "Awe": awe, "kds": kds, "le": le},
    )


# ------------------------------------------------- connecting elements


def tension_yielding(ag: float, fy: float) -> Strength:
    return Strength(fy * ag, 0.90, 1.67, "J4.1(a), Eq. J4-1", "tensile yielding", {"Ag": ag})


def tension_rupture(ae: float, fu: float) -> Strength:
    return Strength(fu * ae, 0.75, 2.00, "J4.1(b), Eq. J4-2", "tensile rupture", {"Ae": ae})


def shear_yielding(agv: float, fy: float) -> Strength:
    return Strength(
        0.60 * fy * agv, 1.00, 1.50, "J4.2(a), Eq. J4-3", "shear yielding", {"Agv": agv}
    )


def shear_rupture(anv: float, fu: float) -> Strength:
    return Strength(0.60 * fu * anv, 0.75, 2.00, "J4.2(b), Eq. J4-4", "shear rupture", {"Anv": anv})


def block_shear(
    agv: float, anv: float, ant: float, fy: float, fu: float, ubs: float = 1.0
) -> Strength:
    """Eq. J4-5: Rn = 0.60FuAnv + UbsFuAnt <= 0.60FyAgv + UbsFuAnt."""
    rup = 0.60 * fu * anv + ubs * fu * ant
    yld = 0.60 * fy * agv + ubs * fu * ant
    return Strength(
        min(rup, yld),
        0.75,
        2.00,
        "J4.3, Eq. J4-5",
        "block shear",
        {"Agv": agv, "Anv": anv, "Ant": ant, "Ubs": ubs},
    )


def compression_element(ag: float, fy: float, lc: float, r: float) -> Strength:
    """J4.4: Lc/r <= 25 uses J4-6; otherwise Chapter E (Eq. E3-2 / E3-3)."""
    slender = lc / r
    if slender <= 25:
        return Strength(
            fy * ag, 0.90, 1.67, "J4.4(a), Eq. J4-6", "compressive yielding", {"Lc/r": slender}
        )
    fe = math.pi**2 * E / slender**2  # E3-4
    if fy / fe <= 2.25:
        fn, eq = 0.658 ** (fy / fe) * fy, "E3-2"
    else:
        fn, eq = 0.877 * fe, "E3-3"
    return Strength(
        fn * ag,
        0.90,
        1.67,
        f"J4.4(b), E3, Eq. {eq}",
        "flexural buckling",
        {"Lc/r": slender, "Fn": fn},
    )


def plate_flexure(t: float, depth: float, fy: float, lb: float = 0.0, cb: float = 1.0) -> Strength:
    """F11 for a rectangular bar bent about its major axis: yielding (F11-1,
    Mn = FyZ <= 1.5FySx) and lateral-torsional buckling (F11-3 to F11-5)."""
    z = t * depth**2 / 4
    sx = t * depth**2 / 6
    mp = min(fy * z, 1.5 * fy * sx)
    slender = lb * depth / t**2
    if slender <= 0.08 * E / fy:
        return Strength(
            mp, 0.90, 1.67, "F11.1, Eq. F11-1", "flexural yielding", {"Z": z, "Lb·d/t²": slender}
        )
    if slender <= 1.9 * E / fy:
        mn = min(cb * (1.52 - 0.274 * slender * fy / E) * fy * sx, mp)
        return Strength(
            mn,
            0.90,
            1.67,
            "F11.2(b), Eq. F11-3",
            "lateral-torsional buckling",
            {"Lb·d/t²": slender},
        )
    fcr = 1.9 * E * cb / slender
    return Strength(
        min(fcr * sx, mp),
        0.90,
        1.67,
        "F11.2(c), Eq. F11-4, F11-5",
        "lateral-torsional buckling",
        {"Fcr": fcr},
    )


# --------------------------------------------- bearing on steel and concrete


def concrete_bearing(a1: float, a2: float, fc: float) -> Strength:
    """J8-1 (A2 = A1) or J8-2: Pp = 0.85fc'A1 sqrt(A2/A1) <= 1.7fc'A1."""
    ratio = max(1.0, a2 / a1)
    pp = min(0.85 * fc * a1 * math.sqrt(ratio), 1.7 * fc * a1)
    return Strength(
        pp,
        0.65,
        2.31,
        "J8, Eq. J8-1" if ratio == 1.0 else "J8, Eq. J8-2",
        "concrete crushing",
        {"A1": a1, "A2": a2, "fc'": fc},
    )


# ------------------------------- flanges and webs with concentrated forces (J10)


def flange_local_bending(tf: float, fyf: float, near_end: bool = False) -> Strength:
    rn = 6.25 * fyf * tf**2 * (0.5 if near_end else 1.0)
    return Strength(rn, 0.90, 1.67, "J10.1, Eq. J10-1", "flange local bending", {"tf": tf})


def web_local_yielding(
    tw: float, k: float, lb: float, fyw: float, near_end: bool = False
) -> Strength:
    if near_end:
        return Strength(
            fyw * tw * (2.5 * k + lb), 1.00, 1.50, "J10.2, Eq. J10-3", "web local yielding"
        )
    return Strength(fyw * tw * (5 * k + lb), 1.00, 1.50, "J10.2, Eq. J10-2", "web local yielding")


def web_local_crippling(
    tw: float, tf: float, d: float, lb: float, fyw: float, distance_from_end: float, qf: float = 1.0
) -> Strength:
    """J10-4, J10-5a or J10-5b (Qf = 1.0 for wide-flange sections)."""
    root = math.sqrt(E * fyw * tf / tw) * qf
    ratio = (tw / tf) ** 1.5
    if distance_from_end >= d / 2:
        rn, eq = 0.80 * tw**2 * (1 + 3 * (lb / d) * ratio) * root, "J10-4"
    elif lb / d <= 0.2:
        rn, eq = 0.40 * tw**2 * (1 + 3 * (lb / d) * ratio) * root, "J10-5a"
    else:
        rn, eq = 0.40 * tw**2 * (1 + (4 * lb / d - 0.2) * ratio) * root, "J10-5b"
    return Strength(rn, 0.75, 2.00, f"J10.3, Eq. {eq}", "web local crippling")


def web_compression_buckling(
    tw: float, h: float, fyw: float, near_end: bool = False, qf: float = 1.0
) -> Strength:
    rn = 24 * tw**3 * math.sqrt(E * fyw) * qf / h * (0.5 if near_end else 1.0)
    return Strength(rn, 0.90, 1.67, "J10.5, Eq. J10-8", "web compression buckling")


def panel_zone_shear(
    fy: float, dc: float, tw: float, pr: float, py: float, method: Method
) -> Strength:
    """J10.6(a): inelastic panel-zone deformation not accounted for in the analysis."""
    alpha = 1.0 if method == "LRFD" else 1.6
    if alpha * pr <= 0.4 * py:
        return Strength(
            0.60 * fy * dc * tw, 0.90, 1.67, "J10.6, Eq. J10-9", "panel-zone shear yielding"
        )
    rn = 0.60 * fy * dc * tw * (1.4 - alpha * pr / py)
    return Strength(rn, 0.90, 1.67, "J10.6, Eq. J10-10", "panel-zone shear yielding")
