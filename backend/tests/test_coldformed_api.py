"""Purlin and girt design endpoints."""

SECTION = {"kind": "cf_lipped_z", "id": "Z1", "D": 200, "B": 70, "lip": 20, "t": 2.0, "R": 3}


def test_wind_cc_roof_and_wall(client):
    body = {
        "surface": "roof", "v": 45, "exposure": "C", "enclosure": "enclosed",
        "eave_height": 7000, "ridge_height": 8200, "roof_angle": 5.7,
        "span": 6000, "spacing": 1500,
    }  # fmt: skip
    r = client.post("/api/v1/coldformed/wind-cc", json=body)
    assert r.status_code == 200, r.text
    res = r.json()
    assert res["figure"] == "Figure 30.3-2A"
    assert [z["zone"] for z in res["zones"]] == ["1'", "1", "2", "3"]
    assert all(z["p_out"] <= -0.766 and z["p_in"] >= 0.766 for z in res["zones"])
    wall = client.post("/api/v1/coldformed/wind-cc", json={**body, "surface": "wall"}).json()
    assert [z["zone"] for z in wall["zones"]] == ["4", "5"]
    steep = client.post("/api/v1/coldformed/wind-cc", json={**body, "roof_angle": 35})
    assert steep.status_code == 422


def test_purlin_design(client):
    body = {
        "section": SECTION, "span": 6000, "spacing": 1500, "slope_deg": 5.7,
        "dead_kpa": 0.15, "live_kpa": 0.57, "wind_in_kpa": 0.77, "wind_out_kpa": -1.85,
        "bridging": 2,
    }  # fmt: skip
    r = client.post("/api/v1/coldformed/purlin", json=body)
    assert r.status_code == 200, r.text
    res = r.json()
    assert res["status"] in ("PASS", "FAIL")
    names = {c["name"] for c in res["checks"]}
    assert {"flexure_in", "flexure_out", "shear", "bending_shear"} <= names
    assert res["buckling"]["Mcrl/My"] > 0 and res["buckling"]["Mcrd/My"] > 0
    bad = client.post("/api/v1/coldformed/purlin", json={**body, "material": "X"})
    assert bad.status_code == 422
