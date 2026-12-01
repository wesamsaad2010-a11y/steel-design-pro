"""Independent cross-check of the linear solver against PyNite (MIT licence,
test dependency only) on a braced 3D portal-frame building with dead and
Chapter 28 wind loads (partial-length member loads, truss bracing)."""

import math

import numpy as np
import pytest

pytest.importorskip("Pynite")
from Pynite import FEModel3D

from steel_engine.analysis.linear import build
from steel_engine.analysis.run import run_linear
from steel_engine.io.schema import ModelData
from steel_engine.loads.gravity import area_load_case
from steel_engine.loads.wind_low_rise import WindLowRiseInput, low_rise_wind_cases
from steel_engine.materials import material_by_id
from steel_engine.model.elements import BuiltUpISection
from steel_engine.model.loads import LoadType
from steel_engine.model.templates import FrameBuildingParams, frame_building
from steel_engine.sections.built_up import built_up_i_properties

DOF = {"ux": "DX", "uy": "DY", "uz": "DZ", "rx": "RX", "ry": "RY", "rz": "RZ"}


def pynite(model, case):
    sm = build(model)
    f = FEModel3D()
    nmap = {n.id: n for n in model.nodes}
    for n in model.nodes:
        f.add_node(str(n.id), n.x, n.y, n.z)
    mat = material_by_id("A992")
    f.add_material("S", mat.E, mat.G, mat.nu, 0)
    for s in model.sections:
        p = built_up_i_properties(s)
        # PyNite bends the strong axis about its local y for this orientation
        f.add_section(s.id, p.A, p.Ix, p.Iy, p.J)
    for m in model.members:
        f.add_member(str(m.id), str(m.node_i), str(m.node_j), "S", m.section)
        if m.element == "truss":
            f.def_releases(str(m.id), Ryi=True, Rzi=True, Ryj=True, Rzj=True, Rxj=True)
        else:
            ri, rj = m.release_i, m.release_j
            f.def_releases(
                str(m.id),
                Rxi=ri.torsion,
                Ryi=ri.my,
                Rzi=ri.mz,
                Rxj=rj.torsion,
                Ryj=rj.my,
                Rzj=rj.mz,
            )
    for s in model.supports:
        f.def_support(str(s.node), s.ux, s.uy, s.uz, s.rx, s.ry, s.rz)
    for d in sm.auto_restrained:
        _, nid, dof = d.split()
        node = f.nodes[nid]
        kw = {k: getattr(node, "support_" + k) for k in DOF.values()}
        kw[DOF[dof]] = True
        f.def_support(nid, *kw.values())
    for ml in case.member_loads:
        m = next(x for x in model.members if x.id == ml.member)
        a, b = nmap[m.node_i], nmap[m.node_j]
        length = math.dist((a.x, a.y, a.z), (b.x, b.y, b.z))
        w2 = ml.w1 if ml.w2 is None else ml.w2
        f.add_member_dist_load(
            str(m.id), "F" + ml.direction[1], ml.w1, w2, ml.x1 * length, ml.x2 * length
        )
    f.analyze_linear(check_stability=False)
    return f


def test_braced_building_matches_pynite():
    g = frame_building(
        FrameBuildingParams(
            width=20000,
            length=24000,
            bays=4,
            eave_height=6000,
            ridge_height=7500,
            bracing_bays=[1, 4],
            column_section="C1",
            rafter_section="R1",
            brace_section="B1",
            strut_section="B1",
            material="A992",
        )
    )
    secs = [
        BuiltUpISection(id="C1", d=500, bf_top=220, tf_top=14, bf_bot=220, tf_bot=14, tw=8),
        BuiltUpISection(id="R1", d=450, bf_top=200, tf_top=12, bf_bot=200, tf_bot=12, tw=6),
        BuiltUpISection(id="B1", d=150, bf_top=150, tf_top=10, bf_bot=150, tf_bot=10, tw=8),
    ]
    md = ModelData.model_validate(
        {
            "plane": "3D",
            "sections": [s.model_dump() for s in secs],
            "nodes": [n.model_dump() for n in g.nodes],
            "members": [m.model_dump() for m in g.members],
            "supports": [s.model_dump() for s in g.supports],
        }
    )
    wind = low_rise_wind_cases(
        md.nodes, md.members, WindLowRiseInput(v_mps=45, exposure="C", enclosure="enclosed")
    )[0]
    dead = area_load_case("D", LoadType.DEAD, 0.3, md.nodes, md.members, projected=False)
    md = md.model_copy(update={"load_cases": [dead, wind]})
    assert {m.element for m in md.members} == {"frame", "truss"}
    assert any(m.release_i.my or m.release_j.my for m in md.members)  # pinned struts
    res = run_linear(md)
    for case, rs in zip(md.load_cases, res.cases, strict=True):
        f = pynite(md, case)
        biggest = max(abs(v) for row in rs.displacements for v in row[1:4])
        assert biggest > 10  # mm, a meaningful deflection
        for row in rs.displacements:
            node = f.nodes[str(int(row[0]))]
            ref = [node.DX["Combo 1"], node.DY["Combo 1"], node.DZ["Combo 1"]]
            assert np.allclose(row[1:4], ref, rtol=1e-5, atol=1e-4 * biggest)
        for row in rs.reactions:
            node = f.nodes[str(int(row[0]))]
            ref = [node.RxnFX["Combo 1"], node.RxnFY["Combo 1"], node.RxnFZ["Combo 1"]]
            assert np.allclose(row[1:4], ref, rtol=1e-5, atol=1e-2)
