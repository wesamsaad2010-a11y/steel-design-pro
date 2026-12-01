from test_loads_api import _portal


def _loaded(client, asd=False):
    model = _portal(client)
    d = client.post(
        "/api/v1/loads/area",
        json={
            "model": model,
            "case_id": "D",
            "type": "D",
            "q_kPa": 0.5,
            "single_width": 6000,
            "self_weight": True,
        },
    ).json()
    lr = client.post("/api/v1/loads/roof-live", json={"model": model, "single_width": 6000}).json()
    model["load_cases"] = [d, lr]
    model["combinations"] = client.post(
        "/api/v1/loads/combinations",
        json={"load_cases": model["load_cases"], "asd": asd, "lrfd": not asd},
    ).json()
    return model


def test_design_run_reports_every_member(client):
    model = _loaded(client)
    model["member_design"] = [{"member": m["id"], "lb_pos": 1500} for m in model["members"]]
    r = client.post("/api/v1/design/run", json={"model": model, "method": "LRFD"})
    assert r.status_code == 200, r.text
    res = r.json()
    assert res["method"] == "LRFD" and "Direct Analysis Method" in res["label"]
    assert res["status"] == "NOT_VALIDATED"  # until checked against the AISC 360-22 text
    assert any("NOT VALIDATED" in w for w in res["warnings"])
    assert len(res["members"]) == len(model["members"])
    for m in res["members"]:
        assert m["status"] in ("PASS", "FAIL")
        names = {c["name"] for c in m["checks"]}
        assert {"compression", "flexure_major", "shear_major", "combined"} <= names
        assert m["lengths"]["Lb+z"] == 1500
    # gravity-only combinations run with notional loads in +X and -X
    assert {v["notional"][0] for v in res["variants"]} == {1.0, -1.0}
    assert res["limits"]["vertical_ratio"] == 180
    assert {c["kind"] for c in res["serviceability"]} == {"vertical"}


def test_design_errors(client):
    model = _loaded(client)
    r = client.post("/api/v1/design/run", json={"model": model, "method": "ASD"})
    assert r.status_code == 422 and "ASD" in r.json()["detail"]
