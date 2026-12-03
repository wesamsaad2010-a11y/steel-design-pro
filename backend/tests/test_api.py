import json

from steel_engine.io import dumps, new_project


def create(client, **overrides):
    body = {"name": "Warehouse A", "location": "Dammam", "building_type": "warehouse"}
    body.update(overrides)
    r = client.post("/api/v1/projects", json=body)
    assert r.status_code == 201, r.text
    return r.json()


def test_health_reports_codes_and_module_status(client):
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert data["supported_codes"] == [{"steel": "AISC 360-22", "loads": "ASCE 7-22"}]
    statuses = {m["key"]: m["status"] for m in data["modules"]}
    assert statuses["projects"] == "AVAILABLE"
    assert statuses["analysis"] == "AVAILABLE"
    assert statuses["design"] == "AVAILABLE"
    assert statuses["connections"] == "AVAILABLE"
    assert statuses["drawings"] == "AVAILABLE"
    assert statuses["reports"] == "NOT_IMPLEMENTED"


def test_create_and_get(client):
    env = create(client, method="ASD", units="US", risk_category="III")
    doc = env["document"]
    assert env["version"] == 1
    assert doc["codes"] == {"steel": "AISC 360-22", "loads": "ASCE 7-22", "method": "ASD"}
    assert doc["settings"]["units"] == "US"
    assert doc["project"]["risk_category"] == "III"
    got = client.get(f"/api/v1/projects/{doc['project']['id']}").json()
    assert got["document"] == doc


def test_create_validation(client):
    assert client.post("/api/v1/projects", json={"name": ""}).status_code == 422
    assert client.post("/api/v1/projects", json={"name": "x", "method": "WSD"}).status_code == 422
    assert client.post("/api/v1/projects", json={"name": "x", "bogus": 1}).status_code == 422


def test_save_with_version_check(client):
    env = create(client)
    pid = env["document"]["project"]["id"]
    doc = env["document"]
    doc["project"]["description"] = "Two-span gable frame"
    r = client.put(f"/api/v1/projects/{pid}", json={"expected_version": 1, "document": doc})
    assert r.status_code == 200, r.text
    assert r.json()["version"] == 2
    assert r.json()["document"]["project"]["description"] == "Two-span gable frame"
    stale = client.put(f"/api/v1/projects/{pid}", json={"expected_version": 1, "document": doc})
    assert stale.status_code == 409
    assert stale.json()["detail"]["current_version"] == 2


def test_save_keeps_created_at_and_rejects_id_mismatch(client):
    env = create(client)
    doc = env["document"]
    pid = doc["project"]["id"]
    original_created = doc["project"]["created_at"]
    doc["project"]["created_at"] = "2000-01-01T00:00:00Z"
    saved = client.put(f"/api/v1/projects/{pid}", json={"document": doc}).json()
    assert saved["document"]["project"]["created_at"] == original_created
    other = create(client, name="Other")["document"]["project"]["id"]
    assert client.put(f"/api/v1/projects/{other}", json={"document": doc}).status_code == 422


def test_get_missing_is_404(client):
    assert client.get("/api/v1/projects/00000000-0000-0000-0000-000000000000").status_code == 404


def test_list_duplicate_archive(client):
    a = create(client, name="A")["document"]["project"]["id"]
    create(client, name="B")
    dup = client.post(f"/api/v1/projects/{a}/duplicate", json={"name": "A2"})
    assert dup.status_code == 201
    assert dup.json()["document"]["project"]["name"] == "A2"
    assert len(client.get("/api/v1/projects").json()) == 3

    assert client.post(f"/api/v1/projects/{a}/archive").json()["document"]["project"]["archived"]
    names = {p["name"] for p in client.get("/api/v1/projects").json()}
    assert names == {"B", "A2"}
    all_names = {p["name"] for p in client.get("/api/v1/projects?include_archived=true").json()}
    assert all_names == {"A", "B", "A2"}
    client.post(f"/api/v1/projects/{a}/unarchive")
    assert len(client.get("/api/v1/projects").json()) == 3


def test_export_then_import_round_trip(client):
    env = create(client, name="Export me")
    pid = env["document"]["project"]["id"]
    r = client.get(f"/api/v1/projects/{pid}/export")
    assert r.status_code == 200
    assert 'filename="Export_me.sdp.json"' in r.headers["content-disposition"]
    exported = r.json()
    assert exported == env["document"]

    # Same id already exists -> stored as a copy with a new id, original untouched.
    imp = client.post("/api/v1/projects/import", json=exported)
    assert imp.status_code == 201
    assert imp.json()["document"]["project"]["id"] != pid
    assert client.get(f"/api/v1/projects/{pid}").json()["version"] == 1


def test_import_migrates_old_schema(client):
    raw = json.loads(dumps(new_project("Legacy")))
    raw["schema_version"] = "0.9.0"
    raw["project"]["units"] = "US"
    del raw["settings"]
    r = client.post("/api/v1/projects/import", json=raw)
    assert r.status_code == 201, r.text
    assert r.json()["migrations_applied"] == [
        "0.9.0 -> 1.0.0",
        "1.0.0 -> 1.1.0",
        "1.1.0 -> 1.2.0",
        "1.2.0 -> 1.3.0",
        "1.3.0 -> 1.4.0",
        "1.4.0 -> 1.5.0",
    ]
    assert r.json()["document"]["settings"]["units"] == "US"


def test_import_rejects_invalid(client):
    assert client.post("/api/v1/projects/import", json={"hello": 1}).status_code == 422
    raw = json.loads(dumps(new_project("Future")))
    raw["schema_version"] = "5.0.0"
    r = client.post("/api/v1/projects/import", json=raw)
    assert r.status_code == 422
    assert "newer" in r.json()["detail"]


def test_export_arabic_name(client):
    env = create(client, name="مستودع الرياض")
    pid = env["document"]["project"]["id"]
    r = client.get(f"/api/v1/projects/{pid}/export")
    assert r.status_code == 200
    disposition = r.headers["content-disposition"]
    assert 'filename="project.sdp.json"' in disposition
    assert "filename*=UTF-8''%D9%85" in disposition
    assert r.json()["project"]["name"] == "مستودع الرياض"
