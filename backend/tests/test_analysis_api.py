import pytest
from test_loads_api import _portal


def test_run_first_and_second_order(client):
    model = _portal(client)
    d = client.post(
        "/api/v1/loads/area",
        json={"model": model, "case_id": "D", "type": "D", "q_kPa": 0.5, "single_width": 6000},
    ).json()
    d["self_weight"] = True
    w = client.post(
        "/api/v1/loads/wind/low-rise",
        json={
            "model": model,
            "v": 45,
            "exposure": "C",
            "enclosure": "enclosed",
            "single_width": 6000,
            "building_length": 36000,
            "include_minimum": False,
        },
    ).json()
    model["load_cases"] = [d, w[0]]
    model["combinations"] = client.post(
        "/api/v1/loads/combinations", json={"load_cases": model["load_cases"], "asd": False}
    ).json()
    r = client.post("/api/v1/analysis/run", json={"model": model})
    assert r.status_code == 200, r.text
    res = r.json()
    assert res["analysis"] == "first_order_linear"
    assert len(res["cases"]) == 2 and len(res["combinations"]) == len(model["combinations"])
    assert all(c["equilibrium"]["ok"] for c in res["cases"] + res["combinations"])
    dead = res["cases"][0]
    assert sum(r[3] for r in dead["reactions"]) == pytest.approx(
        -dead["equilibrium"]["applied"][2], rel=1e-5
    )
    r2 = client.post(
        "/api/v1/analysis/run",
        json={"model": model, "second_order": True},
        headers={"Accept-Encoding": "gzip"},
    )
    assert r2.status_code == 200
    assert r2.json()["analysis"] == "second_order_elastic"
    assert all(c["second_order"] for c in r2.json()["combinations"])


def test_unstable_and_incomplete_models(client):
    model = _portal(client, sections=False)
    model["load_cases"] = [{"id": "D", "type": "D", "nodal_loads": [{"node": 2, "fz": -1000}]}]
    r = client.post("/api/v1/analysis/run", json={"model": model})
    assert r.status_code == 422 and "no section" in r.json()["detail"]
    model = _portal(client)
    model["supports"] = []
    model["load_cases"] = [{"id": "D", "type": "D", "nodal_loads": [{"node": 2, "fz": -1000}]}]
    r = client.post("/api/v1/analysis/run", json={"model": model})
    assert r.status_code == 422 and "supports" in r.json()["detail"]
