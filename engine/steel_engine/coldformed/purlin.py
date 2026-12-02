"""Design of simple-span cold-formed C- and Z-section purlins and girts to
AISI S100-16 (2020) by the Direct Strength Method, with ASCE 7-22 load
combinations and Chapter 30 components-and-cladding wind.

Model and assumptions (stated in every result):

* Simple span, uniformly distributed load normal to the cladding, bending
  about the axis perpendicular to the web. Continuous and lapped spans are
  not covered.
* One flange (the outer flange) is through-fastened to the deck or
  sheathing. Load toward the cladding (gravity on a roof, wind pressure on a
  wall) puts that flange in compression: it is taken as continuously braced
  laterally (no lateral-torsional buckling, Mne = My). Load away from the
  cladding (uplift, suction) puts the free flange in compression: Section
  I6.2.1 (R factor) where the user confirms the system conditions and the
  member meets those that can be checked, otherwise lateral-torsional
  buckling between bridging lines (Section F2) with local (F3.2) and
  distortional (F4) interaction.
* Local and distortional elastic buckling moments by the finite strip method
  (Appendix 2.2) on the centreline geometry with sharp corners. The
  rotational restraint of the sheathing (k_phi) is not counted (conservative).
* Roof slope: dead load acts on the roof surface and roof live load on the
  horizontal projection; their components normal to the roof are used. The
  component parallel to the roof is taken by the sheathing diaphragm and sag
  rods and is not checked here.
* Web crippling at the supports (G5) is not checked: the member is assumed
  to be bolted through the web to a clip.
"""

from __future__ import annotations

import itertools
import math
from functools import lru_cache
from typing import Literal

import numpy as np
from pydantic import BaseModel, Field

from steel_engine.coldformed import aisi
from steel_engine.coldformed.fsm import CrossSection, Strip, refine_minimum, signature_curve
from steel_engine.loads.combinations import CombinationOptions, generate
from steel_engine.materials import material_by_id
from steel_engine.model.elements import ColdFormedSection
from steel_engine.model.loads import LoadCase, LoadType
from steel_engine.sections.cold_formed import cold_formed_properties


class PurlinError(ValueError):
    pass


class PurlinInput(BaseModel):
    member: Literal["purlin", "girt"] = "purlin"
    section: ColdFormedSection
    material: str = "A653-SS50-1"
    span: float = Field(gt=0, description="mm")
    spacing: float = Field(gt=0, description="mm, tributary width")
    slope_deg: float = Field(default=0.0, ge=0, lt=45)
    dead_kpa: float = Field(default=0.0, ge=0, description="cladding etc., excluding self-weight")
    live_kpa: float = Field(
        default=0.0, ge=0, description="roof live load Lr, horizontal projection"
    )
    wind_in_kpa: float = Field(default=0.0, ge=0, description="toward the cladding")
    wind_out_kpa: float = Field(default=0.0, le=0, description="away from the cladding")
    bridging: int = Field(default=0, ge=0, le=4, description="lines of bridging per span")
    r_method: bool = Field(
        default=False,
        description="User confirms conditions (g) and (i) to (n) of Section I6.2.1",
    )
    insulation_mm: float = Field(default=0.0, ge=0, le=152)
    method: Literal["LRFD", "ASD"] = "LRFD"
    deflection_live: float = Field(default=180.0, gt=0, description="span / ratio under Lr")
    deflection_wind: float = Field(default=150.0, gt=0, description="span / ratio under W")
    wind_factor: float = Field(default=1.0, gt=0, le=1.0, description="factor on W for deflection")


class PurlinCheck(BaseModel):
    name: str
    clause: str
    combination: str
    demand: float
    capacity: float
    ratio: float
    x: float
    details: dict[str, float] = {}


class PurlinResult(BaseModel):
    status: Literal["PASS", "FAIL", "NOT_APPLICABLE"]
    label: str
    ratio: float | None
    governing: str | None
    checks: list[PurlinCheck]
    deflections: list[PurlinCheck]
    buckling: dict[str, float]
    combinations: list[dict[str, object]]
    warnings: list[str]
    notes: list[str]


def centreline_model(sec: ColdFormedSection, per_mm: float = 12.0) -> CrossSection:
    """Centreline nodes of a lipped C or Z (sharp corners) for the FSM."""
    t = sec.t
    h = sec.D - t
    b = sec.B - t
    d = sec.lip - t / 2
    sign = 1.0 if sec.kind == "cf_lipped_c" else -1.0  # Z: bottom flange to -x
    pts = [
        (b, h / 2 - d),
        (b, h / 2),
        (0.0, h / 2),
        (0.0, -h / 2),
        (sign * b, -h / 2),
        (sign * b, -h / 2 + d),
    ]
    if d <= 0:
        pts = pts[1:-1]
    nodes: list[tuple[float, float]] = []
    for p, q in itertools.pairwise(pts):
        n = max(2, math.ceil(math.hypot(q[0] - p[0], q[1] - p[1]) / per_mm))
        nodes += [(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n) for k in range(n)]
    nodes.append(pts[-1])
    arr = np.array(nodes)
    strips = tuple(Strip(i, i + 1, t) for i in range(len(arr) - 1))
    return CrossSection(arr, strips, aisi.E, aisi.NU)


@lru_cache(maxsize=256)
def buckling_factors(
    kind: str, D: float, B: float, lip: float, t: float, R: float
) -> dict[str, float]:
    """Elastic local and distortional buckling stresses at the extreme fibre
    D/2 (finite strip, top flange in compression, linear stress over the
    depth) and their half-wavelengths. Mcr = Sf x stress (Eq. 2.3.3.2-1)."""
    sec = ColdFormedSection(kind=kind, id="fsm", D=D, B=B, lip=lip, t=t, R=R)  # type: ignore[arg-type]
    model = centreline_model(sec)
    stress = model.nodes[:, 1] / (D / 2)  # unit stress at the extreme fibre
    curve = signature_curve(model, stress, 0.2 * min(B, D) / 2, 20 * D, 70)
    mins = curve.minima()
    if not mins:
        raise PurlinError("No local buckling minimum found on the signature curve")
    a_l, f_l = refine_minimum(model, stress, mins[0][0])
    out = {"local_stress": f_l, "local_length": a_l}
    if len(mins) > 1:
        a_d, f_d = refine_minimum(model, stress, mins[1][0])
        out |= {"dist_stress": f_d, "dist_length": a_d}
    return out


def _dist_stress_at(sec: ColdFormedSection, length: float) -> float:
    model = centreline_model(sec)
    stress = model.nodes[:, 1] / (sec.D / 2)
    from steel_engine.coldformed.fsm import load_factor

    return load_factor(model, stress, length)


def _flats(sec: ColdFormedSection) -> tuple[float, float, float]:
    """Flat widths of web, flange and lip (Table B4.1-1 definitions)."""
    rt = sec.R + sec.t
    return sec.D - 2 * rt, sec.B - 2 * rt, max(sec.lip - rt, 0.0)


def design_purlin(inp: PurlinInput) -> PurlinResult:
    sec = inp.section
    mat = material_by_id(inp.material)
    if mat is None:
        raise PurlinError(f"Unknown material {inp.material}")
    Fy, Fu = mat.Fy, mat.Fu
    props = cold_formed_properties(sec)
    kind: Literal["C", "Z"] = "C" if sec.kind == "cf_lipped_c" else "Z"
    h_flat, b_flat, d_flat = _flats(sec)
    warnings: list[str] = []
    notes = [
        (
            "Simple span, uniform load normal to the cladding; bending about the axis "
            "perpendicular to the web"
        ),
        (
            "Elastic buckling by the finite strip method (Appendix 2.2), centreline geometry "
            "with sharp corners, sheathing rotational restraint not counted"
        ),
        "Web crippling at the supports (G5) is not checked: web bolted to a clip assumed",
        f"E = {aisi.E:.0f} MPa, G = {aisi.G:.0f} MPa (AISI S100 A1.3)",
    ]
    lim = aisi.dsm_limits(h_flat, b_flat, d_flat, sec.t, sec.R, sec.lip, sec.B, Fy)
    if lim:
        return PurlinResult(
            status="NOT_APPLICABLE",
            label="AISI S100-16 Direct Strength Method",
            ratio=None,
            governing=None,
            checks=[],
            deflections=[],
            buckling={},
            combinations=[],
            warnings=["Outside Table B4.1-1 (DSM): " + "; ".join(lim)],
            notes=notes,
        )
    L = inp.span
    Sf = props.Sx
    My = Sf * Fy  # F2.1-2 / F4.1-4, symmetric about the bending axis
    bf = buckling_factors(sec.kind, sec.D, sec.B, sec.lip, sec.t, sec.R)
    Mcrl = bf["local_stress"] * Sf
    a_d = bf.get("dist_length")
    if a_d is None:
        warnings.append(
            "No distinct distortional minimum on the signature curve: distortional "
            "buckling taken at a half-wavelength of the span"
        )
        a_d = L
    Mcrd_free = _dist_stress_at(sec, a_d) * Sf
    buckling = {
        "My": My,
        "Mcrl": Mcrl,
        "Mcrl/My": Mcrl / My,
        "Lcrl": bf["local_length"],
        "Mcrd": Mcrd_free,
        "Mcrd/My": Mcrd_free / My,
        "Lcrd": a_d,
    }
    # ----------------------------------------------------------- loads (N/mm)
    c = math.cos(math.radians(inp.slope_deg))
    sw = (props.weight_per_m or 0.0) * 9.80665 / 1000.0  # N/mm
    s = inp.spacing
    roof = inp.member == "purlin"
    w = {
        "D": (inp.dead_kpa * 1e-3 * s + sw) * (c if roof else 0.0),
        "Lr": inp.live_kpa * 1e-3 * s * c * c if roof else 0.0,
        "Win": inp.wind_in_kpa * 1e-3 * s,
        "Wout": inp.wind_out_kpa * 1e-3 * s,
    }
    if not roof:
        notes.append(
            "Girt: dead load acts in the plane of the wall (weak axis, carried by sag "
            "rods) and is not combined with the wind"
        )
    cases = []
    for cid, typ in (
        ("D", LoadType.DEAD),
        ("Lr", LoadType.ROOF_LIVE),
        ("Win", LoadType.WIND),
        ("Wout", LoadType.WIND),
    ):
        if cid == "D" or w[cid] != 0:
            cases.append(LoadCase(id=cid, name=cid, type=typ))
    combos = generate(cases, CombinationOptions(lrfd=inp.method == "LRFD", asd=inp.method == "ASD"))
    # ---------------------------------------------------- member strengths
    method = inp.method
    phi = aisi.PHI_B if method == "LRFD" else 1 / aisi.OMEGA_B
    mnl_braced, eq_l = aisi.local_dsm(My, Mcrl)  # Mne = My
    mnd_braced, eq_d = aisi.distortional_dsm(My, Mcrd_free)
    mn_in = min(mnl_braced, mnd_braced)
    clause_in = (
        f"F3.2.1 (Eq. {eq_l}), Mne = My (flange braced by sheathing)"
        if mnl_braced <= mnd_braced
        else f"F4.1 (Eq. {eq_d}), Lm = Lcrd"
    )
    vs = aisi.shear(h_flat, sec.t, Fy)
    va = vs.available(method)
    mao = phi * mnl_braced  # H2: F3 with Mne = My
    nseg = inp.bridging + 1
    lb = L / nseg
    xs = np.linspace(0, L, 4 * nseg * 8 + 1)
    shape_m = xs * (L - xs) / 2  # per unit load
    shape_v = L / 2 - xs
    # uplift / suction strength per segment
    r_lim = aisi.r_factor_simple(sec.D, kind)
    r_fail = aisi.r_method_limits(sec.D, sec.t, sec.B, b_flat, L, sec.lip, Fu, Fy)
    use_r = inp.r_method and not r_fail and r_lim is not None
    if inp.r_method and not use_r:
        warnings.append(
            "R factor method (I6.2.1) not applicable: "
            + ("; ".join(r_fail) if r_fail else "depth outside Table I6.2.1-1")
            + ". Lateral-torsional buckling between bridging lines is used instead"
        )
    seg_out: list[tuple[float, float, str, dict[str, float]]] = []  # (a, Mn, clause, details)
    if use_r and r_lim is not None:
        r = r_lim * (1 - 0.0004 * inp.insulation_mm)  # Table I6.2.1-1, Eq. I6.2.1-3
        mn = r * mnl_braced  # Eq. I6.2.1-1, Mno with Mne = My
        seg_out.append((0.0, mn, "I6.2.1, Eq. I6.2.1-1", {"R": r, "Mno": mnl_braced}))
    else:
        Mcrd_lb = (_dist_stress_at(sec, lb) * Sf) if lb < a_d else Mcrd_free
        for k in range(nseg):
            a, b = k * lb, (k + 1) * lb
            q = [a + lb / 4, a + lb / 2, a + 3 * lb / 4]
            seg = (xs >= a - 1e-6) & (xs <= b + 1e-6)
            mq = [x * (L - x) / 2 for x in q]
            cbv = aisi.cb(float(np.max(shape_m[seg])), *mq)
            if kind == "C":
                fcre = aisi.fcre_c(
                    props.A,
                    Sf,
                    props.rx,
                    props.ry,
                    abs(props.x0 or 0.0),
                    props.J,
                    props.Cw or 0.0,
                    lb,
                    lb,
                    cbv,
                )
            else:
                fcre = aisi.fcre_z(Sf, sec.D, props.Iy / 2, lb, cbv)
            fn, eq_g = aisi.global_stress(fcre, Fy)
            mne = min(Sf * fn, My)  # F2.1-1
            mnl, eq_l2 = aisi.local_dsm(mne, Mcrl)
            mnd, eq_d2 = aisi.distortional_dsm(My, Mcrd_lb)
            mn = min(mnl, mnd)
            clause = (
                f"F2.1 (Eq. {eq_g}, {'F2.1.1-1' if kind == 'C' else 'F2.1.3-2'}) with F3.2.1 (Eq. {eq_l2})"
                if mnl <= mnd
                else f"F4.1 (Eq. {eq_d2}), Lm = {lb:.0f} mm"
            )
            seg_out.append(
                (
                    a,
                    mn,
                    clause,
                    {
                        "Lb": lb,
                        "Cb": cbv,
                        "Fcre": fcre,
                        "Fn": fn,
                        "Mne": mne,
                        "Mnl": mnl,
                        "Mnd": mnd,
                        "Mcrd": Mcrd_lb,
                    },
                )
            )
    # ------------------------------------------------------------- checks
    checks: dict[str, PurlinCheck] = {}

    def offer(chk: PurlinCheck) -> None:
        if chk.name not in checks or chk.ratio > checks[chk.name].ratio:
            checks[chk.name] = chk

    for cmb in combos:
        wq = sum(f * w.get(cid, 0.0) for cid, f in cmb.factors.items())
        if wq == 0:
            continue
        m = wq * shape_m
        v = wq * shape_v
        k = int(np.argmax(np.abs(m)))
        if wq > 0:
            offer(
                PurlinCheck(
                    name="flexure_in",
                    clause=clause_in,
                    combination=cmb.id,
                    demand=abs(m[k]),
                    capacity=phi * mn_in,
                    ratio=abs(m[k]) / (phi * mn_in),
                    x=float(xs[k]),
                    details={"Mnl": mnl_braced, "Mnd": mnd_braced},
                )
            )
        else:
            best = None
            for i, x in enumerate(xs):
                _a0, mn, clause, det = (
                    next(sg for sg in reversed(seg_out) if x >= sg[0] - 1e-6)
                    if not use_r
                    else seg_out[0]
                )
                r = abs(m[i]) / (phi * mn)
                if best is None or r > best[0]:
                    best = (r, i, mn, clause, det)
            assert best is not None
            r, i, mn, clause, det = best
            offer(
                PurlinCheck(
                    name="flexure_out",
                    clause=clause,
                    combination=cmb.id,
                    demand=abs(m[i]),
                    capacity=phi * mn,
                    ratio=r,
                    x=float(xs[i]),
                    details=det,
                )
            )
        kv = int(np.argmax(np.abs(v)))
        offer(
            PurlinCheck(
                name="shear",
                clause=vs.clause,
                combination=cmb.id,
                demand=abs(v[kv]),
                capacity=va,
                ratio=abs(v[kv]) / va,
                x=float(xs[kv]),
                details=vs.details,
            )
        )
        h2 = [aisi.bending_shear(m[i], mao, v[i], va) for i in range(len(xs))]
        kh = int(np.argmax(h2))
        offer(
            PurlinCheck(
                name="bending_shear",
                clause="H2, Eq. H2-1",
                combination=cmb.id,
                demand=h2[kh],
                capacity=1.0,
                ratio=h2[kh],
                x=float(xs[kh]),
                details={"M": abs(m[kh]), "Mao": mao, "V": abs(v[kh]), "Va": va},
            )
        )
    # -------------------------------------------------------- deflections
    defl = []
    Ig = props.Ix
    for cid, ratio, f in (
        ("Lr", inp.deflection_live, 1.0),
        ("Win", inp.deflection_wind, inp.wind_factor),
        ("Wout", inp.deflection_wind, inp.wind_factor),
    ):
        wq = abs(w[cid]) * f
        if wq == 0:
            continue
        ms = wq * L**2 / 8
        ieff = aisi.effective_inertia(Ig, ms, Mcrl, Mcrd_free)
        delta = 5 * wq * L**4 / (384 * aisi.E * ieff)
        limit = L / ratio
        defl.append(
            PurlinCheck(
                name="deflection",
                clause="L2, Eq. L2-1 (Ieff)",
                combination=cid if f == 1 else f"{f:g} {cid}",
                demand=delta,
                capacity=limit,
                ratio=delta / limit,
                x=L / 2,
                details={"Ig": Ig, "Ieff": ieff, "M": ms},
            )
        )
    allc = list(checks.values())
    gov = max(allc + defl, key=lambda c: c.ratio) if allc or defl else None
    status: Literal["PASS", "FAIL"] = "FAIL" if gov is not None and gov.ratio > 1 + 1e-6 else "PASS"
    return PurlinResult(
        status=status,
        label=f"AISI S100-16 (2020) Direct Strength Method, {method}",
        ratio=None if gov is None else round(gov.ratio, 4),
        governing=None if gov is None else gov.name,
        checks=allc,
        deflections=defl,
        buckling={k: float(f"{v:.6g}") for k, v in buckling.items()},
        combinations=[{"id": c.id, "name": c.name, "factors": c.factors} for c in combos],
        warnings=warnings,
        notes=notes,
    )
