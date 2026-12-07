"""Tests for the read-only API (run with: python -m pytest -v)."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
LAYERS = ["fdp", "catalog", "dataset", "distribution"]


def test_health():
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_version_and_headers_agree():
    r = client.get("/api/v1/version")
    body = r.json()
    assert r.status_code == 200
    assert body["field_count"] == 60
    assert len(body["sha256"]) == 64
    assert r.headers["X-Rules-Version"] == body["rules_version"]
    assert r.headers["ETag"] == f'"{body["sha256"]}"'


def test_root_lists_links():
    body = client.get("/").json()
    assert body["links"]["version"] == "/api/v1/version"
    assert len(body["links"]["layers"]) == 4


def test_all_rules_has_four_layers():
    r = client.get("/api/v1/rules")
    assert r.status_code == 200
    assert list(r.json()["layers"]) == LAYERS


def test_each_layer_endpoint():
    for layer in LAYERS:
        r = client.get(f"/api/v1/rules/{layer}")
        assert r.status_code == 200
        assert "fields" in r.json()


def test_field_rule():
    r = client.get("/api/v1/rules/fdp/contact_point")
    assert r.status_code == 200
    assert r.json()["rule_type"] == "pattern"
    assert r.json()["id"] == "fdp.contact_point"


def test_undefined_field_is_reachable():
    r = client.get("/api/v1/rules/catalog/conforms_to")
    assert r.status_code == 200
    assert r.json()["rule_type"] == "undefined"


def test_unknown_layer_gives_404_json():
    r = client.get("/api/v1/rules/nope")
    assert r.status_code == 404
    assert r.json()["error"] == "layer not found"
    assert r.json()["valid_layers"] == LAYERS


def test_unknown_field_gives_404_json():
    r = client.get("/api/v1/rules/fdp/xyz")
    assert r.status_code == 404
    assert r.json() == {"error": "field not found", "layer": "fdp", "field": "xyz"}


def test_proposed_constraints_hidden_by_default():
    r = client.get("/api/v1/rules/fdp/description")
    assert "proposed_constraints" not in r.json()


def test_proposed_constraints_with_flag():
    r = client.get("/api/v1/rules/fdp/description?include_proposed=true")
    assert r.json()["proposed_constraints"]["max_chars"] == 500


def test_rules_cannot_be_changed():
    assert client.post("/api/v1/rules", json={}).status_code == 405
    assert client.put("/api/v1/rules/fdp/title", json={}).status_code == 405
    assert client.delete("/api/v1/rules/fdp").status_code == 405
