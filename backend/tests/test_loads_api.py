import pytest


def _portal(client, sections=True):
    params = {
        "width": 20000,
        "eave_height": 6000,
        "ridge_height": 7000,
        "single_frame": True,
    }
    if sections:
        params |= {"column_section": "S1", "rafter_section": "S1", "material": "A992"}
    g = client.post("/api/v1/templates/frame-building", json=params).json()["model"]
    model = {k: g[k] for k in ("plane", "nodes", "members", "supports")}
    model["sections"] = [
        {
            "kind": "built_up_i",
            "id": "S1",
            "d": 400,
            "bf_top": 200,
            "tf_top": 10,
            "bf_bot": 200,
            "tf_bot": 10,
            "tw": 6,
        }
    ]
    return model


def test_area_and_roof_live(client):
    model = _portal(client)
    r = client.post(
        "/api/v1/loads/area",
        json={"model": model, "case_id": "D", "type": "D", "q_kPa": 0.15, "single_width": 6000},
    )
    assert r.status_code == 200, r.text
    assert r.json()["member_loads"][0]["w1"] == pytest.approx(-0.9)
    r = client.post("/api/v1/loads/roof-live", json={"model": model, "single_width": 6000})
    assert r.status_code == 200
    assert r.json()["status"] == "VALIDATED"
    r = client.post(
        "/api/v1/loads/area", json={"model": model, "case_id": "D", "type": "D", "q_kPa": 0.15}
    )
    assert r.status_code == 422 and "tributary" in r.json()["detail"]
    body = {"model": model, "case_id": "D", "q_kPa": 0.15, "single_width": 6000}
    r = client.post("/api/v1/loads/area", json={**body, "type": "D", "self_weight": True})
    assert r.status_code == 200 and r.json()["self_weight"] is True
    r = client.post("/api/v1/loads/area", json={**body, "type": "L", "self_weight": True})
    assert r.status_code == 422


def test_seismic_and_combinations(client):
    model = _portal(client)
    d = client.post(
        "/api/v1/loads/area",
        json={"model": model, "case_id": "D", "type": "D", "q_kPa": 0.3, "single_width": 6000},
    ).json()
    model["load_cases"] = [d]
    r = client.post(
        "/api/v1/loads/seismic-elf",
        json={
            "model": model,
            "case_id": "EX",
            "direction": "X",
            "sds": 0.5,
            "sd1": 0.3,
            "s1": 0.2,
            "tl": 8,
            "r": 3.5,
            "risk_category": "II",
            "period_type": "steel_moment_frame",
            "dead_cases": ["D"],
        },
    )
    assert r.status_code == 200, r.text
    e = r.json()
    assert sum(n["fx"] for n in e["nodal_loads"]) == pytest.approx(e["generated_by"]["V_N"])
    c = client.post("/api/v1/loads/combinations", json={"load_cases": [d, e], "sds": 0.5}).json()
    assert any(x["clause"] == "ASCE 7-22 2.3.6 (6)" for x in c)
    bad = client.post("/api/v1/loads/combinations", json={"load_cases": [e]})
    assert bad.status_code == 422


def test_wind_velocity_pressure(client):
    r = client.post(
        "/api/v1/loads/wind/velocity-pressure", json={"z": 4000, "v": 45, "exposure": "C"}
    )
    assert r.status_code == 200
    assert r.json()["kz"] == pytest.approx(0.85, abs=0.01)


def test_wind_low_rise(client):
    model = _portal(client)
    body = {"model": model, "v": 45, "exposure": "C", "enclosure": "enclosed"}
    r = client.post("/api/v1/loads/wind/low-rise", json=body)
    assert r.status_code == 422 and "building length" in r.json()["detail"]
    body |= {"single_width": 6000, "building_length": 36000}
    r = client.post("/api/v1/loads/wind/low-rise", json=body)
    assert r.status_code == 200, r.text
    cases = r.json()
    assert len(cases) == 18  # 16 Figure 28.3-1 cases + 2 minimum-load cases
    assert all(c["type"] == "W" for c in cases)
    assert cases[0]["status"] == "NOT_VALIDATED"
    r = client.post("/api/v1/loads/wind/low-rise", json=body | {"enclosure": "open"})
    assert r.status_code == 422


def test_rain_area_load_is_deferred(client):
    model = _portal(client)
    r = client.post(
        "/api/v1/loads/area",
        json={"model": model, "case_id": "R", "type": "R", "q_kPa": 0.5, "single_width": 6000},
    )
    assert r.status_code == 422
