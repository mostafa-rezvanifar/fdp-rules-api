"""Tests for the checker web page served by the API."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_page_is_served_as_html():
    r = client.get("/app")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/html")
    assert "FDP Metadata Checker" in r.text


def test_page_has_strict_content_security_policy():
    csp = client.get("/app").headers["content-security-policy"]
    assert "default-src 'self'" in csp
    assert "unsafe-inline" not in csp


def test_page_loads_only_its_own_files():
    html = client.get("/app").text
    assert "https://" not in html and "http://" not in html
    assert "/static/app.js" in html and "/static/style.css" in html


def test_static_files_are_served():
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/static/style.css").status_code == 200


def test_root_links_to_the_page():
    assert client.get("/").json()["links"]["app"] == "/app"


def test_page_is_not_in_the_api_docs():
    paths = client.get("/openapi.json").json()["paths"]
    assert "/app" not in paths


def test_unknown_static_file_is_404():
    assert client.get("/static/nope.js").status_code == 404
