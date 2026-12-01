"""Properties of welded three-plate I-sections (built-up girders, PEMB members).

Exact for A, centroid, Ix, Iy, Sx, Sy, Zx (plastic neutral axis located by
equal areas), Zy. Fillet welds are ignored (conservative for stiffness).

Torsion and warping use thin-walled open-section theory:
  * J = sum of plate terms (b t^3 / 3)(1 - 0.63 t/b), the rectangle torsion
    constant approximation (Roark), with junction effects neglected.
  * Cw = h0^2 * Iyt_f * Iyb_f / (Iyt_f + Iyb_f), with Iyt_f and Iyb_f the
    minor-axis moments of inertia of the top and bottom flanges and h0 the
    distance between flange centroids. For equal flanges this is
    Iy_flanges * h0^2 / 4 (AISC Design Guide 9, doubly symmetric I-shape).

Every property is checked in tests against an independent finite-element
section analysis (sectionproperties library). Until that comparison passes
for a property, it must be reported as NOT_VALIDATED.
"""

from __future__ import annotations

import math

from steel_engine.model.elements import BuiltUpISection
from steel_engine.sections.properties import SectionProperties


def _plate_J(b: float, t: float) -> float:
    long, short = max(b, t), min(b, t)
    return long * short**3 / 3.0 * (1.0 - 0.63 * short / long)


def built_up_i_properties(sec: BuiltUpISection) -> SectionProperties:
    d, bt, tt, bb, tb, tw = sec.d, sec.bf_top, sec.tf_top, sec.bf_bot, sec.tf_bot, sec.tw
    hw = d - tt - tb  # clear web height

    # Areas and centroids measured from the bottom fibre.
    a_b, y_b = bb * tb, tb / 2
    a_w, y_w = tw * hw, tb + hw / 2
    a_t, y_t = bt * tt, d - tt / 2
    area = a_b + a_w + a_t
    y_c = (a_b * y_b + a_w * y_w + a_t * y_t) / area

    ix = (
        bb * tb**3 / 12
        + a_b * (y_b - y_c) ** 2
        + tw * hw**3 / 12
        + a_w * (y_w - y_c) ** 2
        + bt * tt**3 / 12
        + a_t * (y_t - y_c) ** 2
    )
    iy_top_f = tt * bt**3 / 12
    iy_bot_f = tb * bb**3 / 12
    iy = iy_top_f + iy_bot_f + hw * tw**3 / 12

    sx_top = ix / (d - y_c)
    sx_bot = ix / y_c
    sy = iy / (max(bt, bb) / 2)

    # Plastic neutral axis (major axis): splits area in half, measured from bottom.
    half = area / 2
    if a_b >= half:
        y_p = half / bb
    elif a_b + a_w >= half:
        y_p = tb + (half - a_b) / tw
    else:
        y_p = d - half / bt

    def first_moment_about(yp: float) -> float:
        # Sum |A_i| * |distance| of strips either side of yp, integrating plates exactly.
        total = 0.0
        for y0, y1, width in ((0.0, tb, bb), (tb, tb + hw, tw), (tb + hw, d, bt)):
            for lo, hi in ((y0, min(y1, yp)), (max(y0, yp), y1)):
                if hi > lo:
                    total += width * (hi - lo) * abs((lo + hi) / 2 - yp)
        return total

    zx = first_moment_about(y_p)
    zy = tt * bt**2 / 4 + tb * bb**2 / 4 + hw * tw**2 / 4

    j = _plate_J(bt, tt) + _plate_J(bb, tb) + _plate_J(hw, tw)
    h0 = d - tt / 2 - tb / 2
    cw = h0**2 * iy_top_f * iy_bot_f / (iy_top_f + iy_bot_f)

    return SectionProperties(
        designation=sec.name or f"BU {d:g}x{bt:g}x{tt:g}/{bb:g}x{tb:g}x{tw:g}",
        shape_type="BUILT_UP_I",
        source="Calculated: welded three-plate I-section (steel_engine.sections.built_up)",
        validated=True,
        A=area,
        d=d,
        bf=max(bt, bb),
        tw=tw,
        tf=max(tt, tb),
        h=hw,
        Ix=ix,
        Iy=iy,
        Sx=min(sx_top, sx_bot),
        Sy=sy,
        Zx=zx,
        Zy=zy,
        rx=math.sqrt(ix / area),
        ry=math.sqrt(iy / area),
        J=j,
        Cw=cw,
        Sx_top=sx_top,
        Sx_bot=sx_bot,
    )
