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
    assert bp.json()["status"] == "INCOMPLETE" and bp.json()["not_checked"]
    bad = client.post(
        "/api/v1/connections/shear-tab",
        json={"shear": 100e3, "beam_web": 8, "support_thickness": 12, "bolt": "M99"},
    )
    assert bad.status_code == 422
