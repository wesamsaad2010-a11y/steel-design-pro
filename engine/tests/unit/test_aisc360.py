"""AISC 360-22 strength equations: hand calculations, continuity at the
limits between regimes (which checks the Lp, Lr and lambda limits), and the
AISC Manual design tables where the licensed shapes database is installed."""

import math

import pytest

from steel_engine.design import aisc360 as A
from steel_engine.model.elements import BuiltUpISection
from steel_engine.sections import aisc
from steel_engine.sections.built_up import built_up_i_properties

E, G, FY = 200_000.0, 77_200.0, 345.0
KSI = 6.894757293168361
KIP = 4448.2216152605


def bu(d, bf, tf, tw):
    return A.i_section(
        built_up_i_properties(
            BuiltUpISection(id="S", d=d, bf_top=bf, tf_top=tf, bf_bot=bf, tf_bot=tf, tw=tw)
        )
    )


COMPACT = bu(400, 200, 14, 10)  # bf/2tf = 7.1, h/tw = 37.2


def test_classification_limits():
    s = COMPACT
    fl = A.flange_flexure(s, E, FY)
    assert fl.lambda_p == pytest.approx(0.38 * math.sqrt(E / FY))
    kc = 4 / math.sqrt(s.h / s.tw)
    assert A.kc(s) == pytest.approx(min(max(kc, 0.35), 0.76))
    assert fl.lambda_r == pytest.approx(0.95 * math.sqrt(A.kc(s) * E / (0.7 * FY)))
    assert fl.cls == "compact" and A.web_flexure(s, E, FY).cls == "compact"
    assert A.web_compression(s, E, FY).lambda_r == pytest.approx(1.49 * math.sqrt(E / FY))
    assert A.flange_compression(s, E, FY).lambda_r == pytest.approx(
        0.64 * math.sqrt(A.kc(s) * E / FY)
    )


def test_f2_hand_calculation_and_continuity():
    s = COMPACT
    mp = FY * s.Zx
    lp = 1.76 * s.ry * math.sqrt(E / FY)
    rts = math.sqrt(math.sqrt(s.Iy * s.Cw) / s.Sx)
    jc = s.J / (s.Sx * (s.d - s.tf))
    lr = 1.95 * rts * E / (0.7 * FY) * math.sqrt(jc + math.sqrt(jc**2 + 6.76 * (0.7 * FY / E) ** 2))
    assert A.flexure_major(s, E, FY, lp, 1.0).nominal == pytest.approx(mp)
    mid = 0.5 * (lp + lr)
    r = A.flexure_major(s, E, FY, mid, 1.0)
    assert r.nominal == pytest.approx(mp - (mp - 0.7 * FY * s.Sx) * 0.5)
    assert r.details["Lr"] == pytest.approx(lr)
    # inelastic (F2-2) and elastic (F2-3) LTB meet at Lr: Mn = 0.7 Fy Sx
    # (to the rounding of the constants 1.95 and 6.76 in Eq. F2-6)
    below = A.flexure_major(s, E, FY, lr * (1 - 1e-9), 1.0).nominal
    above = A.flexure_major(s, E, FY, lr * (1 + 1e-9), 1.0).nominal
    assert below == pytest.approx(0.7 * FY * s.Sx, rel=1e-6)
    assert above == pytest.approx(below, rel=3e-3)
    # Cb raises the strength but never above Mp
    assert A.flexure_major(s, E, FY, mid, 1.3).nominal == pytest.approx(min(1.3 * r.nominal, mp))
    assert r.available("LRFD") == pytest.approx(0.9 * r.nominal)
    assert r.available("ASD") == pytest.approx(r.nominal / 1.67)


def test_flange_local_buckling_f3_continuity():
    s0 = bu(400, 300, 10, 10)
    fl = A.flange_flexure(s0, E, FY)
    assert fl.cls == "noncompact"
    r = A.flexure_major(s0, E, FY, 1.0, 1.0)
    mp = FY * s0.Zx
    expect = mp - (mp - 0.7 * FY * s0.Sx) * (fl.ratio - fl.lambda_p) / (fl.lambda_r - fl.lambda_p)
    assert r.limit_state == "flange local buckling" and r.nominal == pytest.approx(expect)
    # at lambda_r the slender equation F3-2 gives 0.9 E kc Sx / lambda_r^2 = 0.7 Fy Sx / 0.95^2 * 0.9
    s1 = bu(400, 500, 8, 10)
    slender = A.flexure_major(s1, E, FY, 1.0, 1.0)
    assert A.flange_flexure(s1, E, FY).cls == "slender"
    assert slender.clause.endswith("F3-2")
    assert slender.nominal == pytest.approx(0.9 * E * A.kc(s1) * s1.Sx / s1.flange_ratio**2)


def test_noncompact_web_f4_and_slender_web_f5():
    s4 = bu(900, 250, 16, 8)  # h/tw = 108.5: noncompact web
    assert A.web_flexure(s4, E, FY).cls == "noncompact"
    r4 = A.flexure_major(s4, E, FY, 1.0, 1.0)
    assert r4.clause.startswith("F4")
    rpc = r4.details["Rpc"]
    mp = min(FY * s4.Zx, 1.6 * FY * s4.Sx)
    assert 1.0 <= rpc <= mp / (FY * s4.Sx)
    assert r4.nominal == pytest.approx(rpc * FY * s4.Sx)
    s5 = bu(1200, 250, 16, 6)  # h/tw = 194.7: slender web
    assert A.web_flexure(s5, E, FY).cls == "slender"
    r5 = A.flexure_major(s5, E, FY, 1.0, 1.0)
    aw = min(s5.h * s5.tw / (s5.bf * s5.tf), 10)
    rpg = 1 - aw / (1200 + 300 * aw) * (s5.h / s5.tw - 5.7 * math.sqrt(E / FY))
    assert r5.details["Rpg"] == pytest.approx(rpg)
    assert r5.nominal == pytest.approx(rpg * FY * s5.Sx)
    # F5 LTB: at Lr the elastic stress is 0.7 Fy on both sides
    lr = r5.details["Lr"]
    lo = A.flexure_major(s5, E, FY, lr * (1 - 1e-9), 1.0).nominal
    hi = A.flexure_major(s5, E, FY, lr * (1 + 1e-9), 1.0).nominal
    assert lo == pytest.approx(rpg * 0.7 * FY * s5.Sx, rel=1e-6)
    assert hi == pytest.approx(lo, rel=1e-6)
    assert any("F13.2" in n for n in r5.notes) is (s5.h / s5.tw > 0.40 * E / FY)


def test_compression_e3_e7():
    s = COMPACT
    lc = 3000.0  # Fy / Fe < 2.25: Eq. E3-2
    fe = math.pi**2 * E / (lc / s.ry) ** 2
    fcr = 0.658 ** (FY / fe) * FY
    r = A.compression(s, E, G, FY, lc, lc, lc)
    assert r.details["Fe"] == pytest.approx(fe)
    assert r.nominal == pytest.approx(fcr * s.A)
    assert r.available("LRFD") == pytest.approx(0.9 * fcr * s.A)
    long = A.compression(s, E, G, FY, 6000.0, 6000.0, 6000.0)  # Fy / Fe > 2.25: E3-3
    assert long.details["Fn"] == pytest.approx(0.877 * long.details["Fe"])
    # E3-2 and E3-3 meet at Fy/Fe = 2.25
    assert 0.658**2.25 * FY == pytest.approx(0.877 * FY / 2.25, rel=3e-3)
    # torsional buckling governs a long torsional length
    rt = A.compression(s, E, G, FY, 1.0, 1.0, 40_000.0)
    assert rt.limit_state == "torsional buckling"
    # slender web: effective width by E7-2 / E7-3 with c1 = 0.18, c2 = 1.31
    s5 = bu(800, 300, 16, 6)
    r5 = A.compression(s5, E, G, FY, 1000.0, 1000.0, 1000.0)
    fcr5 = r5.details["Fn"]
    lam, lr = s5.h / s5.tw, 1.49 * math.sqrt(E / FY)
    fel = (1.31 * lr / lam) ** 2 * FY
    be = s5.h * (1 - 0.18 * math.sqrt(fel / fcr5)) * math.sqrt(fel / fcr5)
    # the flanges (bf/2tf = 9.4 > 0.64 sqrt(kc E/Fy) = 9.2) are slender too: c1 = 0.22, c2 = 1.49
    lam_f, lr_f, b = s5.bf / (2 * s5.tf), A.flange_compression(s5, E, FY).lambda_r, s5.bf / 2
    assert lam_f > lr_f
    fel_f = (1.49 * lr_f / lam_f) ** 2 * FY
    be_f = b
    if lam_f > lr_f * math.sqrt(FY / fcr5):
        be_f = min(b, b * (1 - 0.22 * math.sqrt(fel_f / fcr5)) * math.sqrt(fel_f / fcr5))
    expect = s5.A - (s5.h - be) * s5.tw - 4 * (b - be_f) * s5.tf
    assert r5.details["Ae"] == pytest.approx(expect)
    assert r5.clause.startswith("E7")


def test_shear_and_cb_and_interaction():
    s = bu(900, 250, 16, 6)  # h/tw = 145: shear buckling, kv = 5.34
    v = A.shear_major(s, E, FY)
    cv1 = 1.10 * math.sqrt(5.34 * E / FY) / (s.h / s.tw)
    assert v.nominal == pytest.approx(0.6 * FY * s.d * s.tw * cv1)
    assert (v.phi, v.omega) == (0.90, 1.67)
    assert A.shear_major(COMPACT, E, FY).details["Cv1"] == 1.0
    assert A.cb(1, 1, 1, 1) == pytest.approx(1.0)
    # simply supported, uniform load: quarter points 0.75 M, midspan M
    assert A.cb(1, 0.75, 1, 0.75) == pytest.approx(12.5 / (2.5 + 2.25 + 4 + 2.25))
    assert A.interaction(50, 100, 30, 100, 0, 100) == pytest.approx((0.5 + 8 / 9 * 0.3, "H1-1a"))
    assert A.interaction(10, 100, 30, 100, 10, 100) == pytest.approx((0.05 + 0.4, "H1-1b"))


def test_unsupported_shapes_are_refused():
    from steel_engine.model.elements import ColdFormedSection
    from steel_engine.sections.cold_formed import cold_formed_properties

    cf = cold_formed_properties(
        ColdFormedSection(id="P", kind="cf_lipped_c", D=200, B=75, lip=20, t=2, R=3)
    )
    with pytest.raises(A.DesignNotSupported):
        A.i_section(cf)
    unequal = built_up_i_properties(
        BuiltUpISection(id="U", d=500, bf_top=200, tf_top=12, bf_bot=250, tf_bot=12, tw=8)
    )
    with pytest.raises(A.DesignNotSupported, match="singly symmetric"):
        A.i_section(unequal)


@pytest.mark.skipif(not aisc.available(), reason="AISC shapes database not imported")
def test_aisc_manual_design_tables():
    """Values of the AISC Steel Construction Manual (16th ed.) tables, Fy = 50 ksi."""
    e, g, fy = 29_000 * KSI, 11_200 * KSI, 50 * KSI
    kft = KIP * 304.8
    w18 = A.i_section(aisc.get("W18X50"))
    assert A.flexure_major(w18, e, fy, 1.0, 1.0).available("LRFD") / kft == pytest.approx(
        379, abs=0.6
    )
    assert A.shear_major(w18, e, fy).available("LRFD") / KIP == pytest.approx(192, abs=0.6)
    w14 = A.i_section(aisc.get("W14X90"))  # noncompact flange
    assert A.flexure_major(w14, e, fy, 1.0, 1.0).available("LRFD") / kft == pytest.approx(
        574, abs=0.6
    )
    w14b = A.i_section(aisc.get("W14X132"))
    lc = 30 * 304.8
    assert A.compression(w14b, e, g, fy, lc, lc, lc).available("LRFD") / KIP == pytest.approx(
        892, abs=1.5
    )


def test_minor_axis_flexure_and_shear_slender_flanges():
    """F6-3/F6-4 with Fcr = 0.70E/(b/tf)^2 and G6 with Cv2 from G2-9 to G2-11."""
    s = bu(400, 400, 8, 10)  # bf/2tf = 25 > 1.0 sqrt(E/Fy) = 24.1
    r = A.flexure_minor(s, E, FY)
    assert r.clause.endswith("F6-3, F6-4")
    assert r.nominal == pytest.approx(0.70 * E / 25**2 * s.Sy)
    # Cv2 regimes with kv = 1.2: limits 1.10 and 1.37 sqrt(kv E / Fy)
    k = math.sqrt(1.2 * E / FY)
    assert A._cv2(1.10 * k, 1.2, E, FY) == pytest.approx(1.0)
    assert A._cv2(1.2 * k, 1.2, E, FY) == pytest.approx(1.10 / 1.2)
    # G2-10 and G2-11 meet at 1.37 sqrt(kv E/Fy) (1.10/1.37 vs 1.51/1.37^2)
    assert A._cv2(1.37 * k, 1.2, E, FY) == pytest.approx(1.10 / 1.37)
    assert A._cv2(2 * k, 1.2, E, FY) == pytest.approx(1.51 / 4)
    v = A.shear_minor(s, E, FY)
    assert 25 < 1.10 * k  # Cv2 = 1 even for this slender flange
    assert v.nominal == pytest.approx(2 * 0.6 * FY * 400 * 8)
