import pytest
from steel_engine.sections import aisc, european


def test_materials(client):
    data = client.get("/api/v1/materials").json()
    ids = {m["id"] for m in data}
    assert {"A992", "A36", "A500C-RECT", "A1011-SS50"} <= ids
    a992 = next(m for m in data if m["id"] == "A992")
    assert a992["Fy"] == pytest.approx(344.738, abs=0.001)


def test_families_report_availability(client):
    fams = {f["key"]: f for f in client.get("/api/v1/sections/families").json()}
    assert fams["BUILT_UP_I"]["available"] is True
    assert fams["W"]["available"] is aisc.available()


@pytest.mark.skipif(not aisc.available(), reason="AISC database not imported")
def test_aisc_search_and_get(client):
    hits = client.get("/api/v1/sections/aisc", params={"family": "W", "q": "W18X3"}).json()
    assert hits and all(h["designation"].startswith("W18X3") for h in hits)
    w = client.get("/api/v1/sections/aisc/W18X35").json()
    assert w["source"] == "AISC Shapes Database v16.0"
    assert client.get("/api/v1/sections/aisc/W1X1").status_code == 404


def test_built_up_and_cold_formed_properties(client):
    r = client.post(
        "/api/v1/sections/properties",
        json={
            "kind": "built_up_i",
            "id": "R1",
            "d": 600,
            "bf_top": 250,
            "tf_top": 16,
            "bf_bot": 250,
            "tf_bot": 16,
            "tw": 8,
        },
    )
    assert r.status_code == 200
    assert r.json()["A"] == pytest.approx(12544)
    r = client.post(
        "/api/v1/sections/properties",
        json={"kind": "cf_lipped_z", "id": "P1", "D": 200, "B": 70, "lip": 20, "t": 2, "R": 3},
    )
    assert r.status_code == 200
    assert r.json()["shape_type"] == "CF_LIPPED_Z"
    bad = client.post("/api/v1/sections/properties", json={"kind": "built_up_i", "id": "x"})
    assert bad.status_code == 422


def test_frame_template(client):
    r = client.post(
        "/api/v1/templates/frame-building",
        json={
            "width": 24000,
            "length": 36000,
            "bays": 6,
            "eave_height": 7000,
            "ridge_height": 8200,
            "bracing_bays": [1, 6],
        },
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["model"]["plane"] == "3D"
    codes = {i["code"] for i in body["issues"]}
    assert codes == {"section_unassigned"}  # geometry is clean; sections not chosen yet
    bad = client.post(
        "/api/v1/templates/frame-building",
        json={"width": 24000, "eave_height": 7000, "ridge_height": 6000, "single_frame": True},
    )
    assert bad.status_code == 422


def test_canopy_and_truss_templates(client):
    assert (
        client.post(
            "/api/v1/templates/canopy",
            json={"column_height": 3000, "cantilever_right": 5000, "single_frame": True},
        ).status_code
        == 200
    )
    r = client.post("/api/v1/templates/truss", json={"span": 18000, "depth": 1800, "panels": 6})
    assert r.status_code == 200
    assert r.json()["model"]["plane"] == "XZ"


def test_project_saves_model_and_checks_it(client):
    env = client.post("/api/v1/projects", json={"name": "Model test"}).json()
    doc = env["document"]
    gen = client.post(
        "/api/v1/templates/frame-building",
        json={
            "width": 18000,
            "eave_height": 6000,
            "ridge_height": 7000,
            "single_frame": True,
            "column_section": "COL",
            "rafter_section": "RAF",
        },
    ).json()["model"]
    doc["model"].update(
        {
            "plane": gen["plane"],
            "nodes": gen["nodes"],
            "members": gen["members"],
            "supports": gen["supports"],
            "sections": [
                {
                    "kind": "built_up_i",
                    "id": "COL",
                    "d": 500,
                    "bf_top": 200,
                    "tf_top": 12,
                    "bf_bot": 200,
                    "tf_bot": 12,
                    "tw": 6,
                },
                {
                    "kind": "built_up_i",
                    "id": "RAF",
                    "d": 450,
                    "bf_top": 180,
                    "tf_top": 10,
                    "bf_bot": 180,
                    "tf_bot": 10,
                    "tw": 5,
                },
            ],
            "template": {"name": "frame_building", "params": {"width": 18000}},
        }
    )
    pid = doc["project"]["id"]
    saved = client.put(f"/api/v1/projects/{pid}", json={"document": doc})
    assert saved.status_code == 200, saved.text
    assert len(saved.json()["document"]["model"]["members"]) == 4
    issues = client.post("/api/v1/model/check", json=saved.json()["document"]["model"]).json()
    assert [i for i in issues if i["severity"] == "error"] == []

    # A member pointing at a section that does not exist is reported
    doc["model"]["members"][0]["section"] = "MISSING"
    issues = client.post("/api/v1/model/check", json=doc["model"]).json()
    assert "missing_section" in {i["code"] for i in issues}


def test_european_families_report_availability(client):
    fams = {f["key"]: f for f in client.get("/api/v1/sections/families").json()}
    assert fams["IPE"]["available"] is european.available()


@pytest.mark.skipif(not european.available(), reason="EN catalogue not imported")
def test_european_search_get_and_properties(client):
    hits = client.get("/api/v1/sections/en", params={"family": "IPE", "q": "IPE 30"}).json()
    assert any(h["designation"] == "IPE 300" for h in hits)
    assert client.get("/api/v1/sections/en/HE 300 B").json()["shape_type"] == "HE"
    assert client.get("/api/v1/sections/en/IPE 999").status_code == 404
    r = client.post(
        "/api/v1/sections/properties", json={"kind": "en", "id": "S1", "designation": "UPE 200"}
    )
    assert r.status_code == 200 and r.json()["x0"] < 0
