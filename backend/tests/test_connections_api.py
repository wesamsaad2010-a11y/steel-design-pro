"""Connection design endpoints."""


def test_catalogue(client):
    r = client.get("/api/v1/connections/catalogue")
    assert r.status_code == 200
    names = [b["name"] for b in r.json()["bolts"]]
    assert "M20" in names and '3/4"' in names


def test_shear_tab_gusset_base_plate(client):
    tab = client.post(
        "/api/v1/connections/shear-tab",
        json={"shear": 100e3, "beam_web": 8, "support_thickness": 12},
    )
    assert tab.status_code == 200, tab.text
    assert tab.json()["status"] in ("PASS", "FAIL")
    assert tab.json()["label"] == "AISC 360-22 Chapter J, LRFD"
    g = client.post(
        "/api/v1/connections/gusset",
        json={"tension": 300e3, "brace_thickness": 10, "weld_length": 250, "support_thickness": 16},
    )
    assert g.status_code == 200, g.text
    assert {c["name"] for c in g.json()["checks"]} >= {"bolt_group", "gusset_block_shear", "weld"}
    bp = client.post(
        "/api/v1/connections/base-plate",
        json={"compression": 500e3, "plate_b": 300, "plate_n": 400, "plate_thickness": 20,
              "pedestal_b": 500, "pedestal_n": 600},
    )  # fmt: skip
    assert bp.status_code == 200, bp.text
    assert bp.json()["status"] == "PASS" and not bp.json()["not_checked"]
    assert any(c["name"] == "plate_bending_compression" for c in bp.json()["checks"])
    asd = client.post(
        "/api/v1/connections/base-plate",
        json={"method": "ASD", "tension": 100e3, "plate_b": 300, "plate_n": 400,
              "plate_thickness": 20, "pedestal_b": 500, "pedestal_n": 600},
    )  # fmt: skip
    assert asd.json()["status"] in ("INCOMPLETE", "FAIL") and asd.json()["not_checked"]
    bad = client.post(
        "/api/v1/connections/shear-tab",
        json={"shear": 100e3, "beam_web": 8, "support_thickness": 12, "bolt": "M99"},
    )
    assert bad.status_code == 422


def test_end_plate(client):
    body = {
        "moment": 300e6, "shear": 150e3, "beam_depth": 600, "beam_flange_width": 220,
        "beam_flange_thickness": 14, "beam_web": 8, "plate_width": 240, "plate_thickness": 25,
        "bolt": "M24", "gauge": 130, "pf_outer": 50, "pf_inner": 50, "edge": 45,
        "web_weld": 6, "flange_weld": 10, "column_depth": 500, "column_flange_width": 250,
        "column_flange_thickness": 16, "column_web": 10, "column_k": 22,
    }  # fmt: skip
    r = client.post("/api/v1/connections/end-plate", json=body)
    assert r.status_code == 200, r.text
    js = r.json()
    assert js["label"].startswith("AISC Design Guide 4")
    assert {"bolt_rupture", "end_plate_yielding", "column_flange_yielding"} <= {
        c["name"] for c in js["checks"]
    }
    bad = client.post("/api/v1/connections/end-plate", json={**body, "configuration": "8ES"})
    assert bad.status_code == 422
