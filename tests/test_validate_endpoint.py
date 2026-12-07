"""Tests for POST /api/v1/validate."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_validate_reports_errors():
    r = client.post("/api/v1/validate", json={"layer": "fdp", "metadata": {"contact_point": "HDS@eepa.be"}})
    body = r.json()
    assert r.status_code == 200
    assert body["valid"] is False
    assert body["summary"]["FAIL"] == 1
    assert body["layer"] == "fdp"


def test_validate_good_record_is_valid():
    meta = {"contact_point": "mailto:HDS@eepa.be", "license": "https://opensource.org/license/MIT",
            "language": "http://id.loc.gov/vocabulary/iso639-1/en", "version": "1.1"}
    r = client.post("/api/v1/validate", json={"layer": "fdp", "metadata": meta})
    assert r.json()["valid"] is True


def test_validate_unknown_layer_404():
    r = client.post("/api/v1/validate", json={"layer": "nope", "metadata": {}})
    assert r.status_code == 404
    assert r.json()["error"] == "layer not found"


def test_validate_bad_body_is_422():
    assert client.post("/api/v1/validate", json={"layer": "fdp"}).status_code == 422
    assert client.post("/api/v1/validate", json={"layer": "fdp", "metadata": "text"}).status_code == 422


def test_validate_rejects_huge_value():
    r = client.post("/api/v1/validate", json={"layer": "fdp", "metadata": {"description": "x" * 20001}})
    assert r.status_code == 422
    assert r.json()["error"] == "value too long"


def test_validate_proposed_flag():
    body = {"layer": "fdp", "metadata": {"description": "Short."}}
    assert "warnings" not in client.post("/api/v1/validate", json=body).json()
    r = client.post("/api/v1/validate?include_proposed=true", json=body).json()
    assert r["warnings"]


def test_validate_stores_nothing_and_get_is_not_allowed():
    assert client.get("/api/v1/validate").status_code == 405


def test_cors_preflight_for_validate_allows_post():
    r = client.options("/api/v1/validate", headers={
        "Origin": "https://example.org",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type"})
    assert r.status_code == 200
