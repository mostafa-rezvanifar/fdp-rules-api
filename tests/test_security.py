"""Security tests: rate limit, CORS, standard headers."""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import app as main_app
from app.security import RateLimitMiddleware

main_client = TestClient(main_app)


def make_small_app(limit, clock):
    """A tiny app with a very low limit, so the limit is easy to reach."""
    small = FastAPI()

    @small.get("/api/v1/ping")
    def ping():
        return {"ok": True}

    @small.get("/api/v1/health")
    def health():
        return {"status": "ok"}

    small.add_middleware(RateLimitMiddleware, limit=limit, window=60.0, clock=clock)
    return small


def test_rate_limit_blocks_after_limit():
    client = TestClient(make_small_app(3, lambda: 0.0))
    assert [client.get("/api/v1/ping").status_code for _ in range(3)] == [200] * 3
    r = client.get("/api/v1/ping")
    assert r.status_code == 429
    assert r.json()["error"] == "rate limit exceeded"
    assert int(r.headers["Retry-After"]) >= 1


def test_health_is_never_limited():
    client = TestClient(make_small_app(1, lambda: 0.0))
    client.get("/api/v1/ping")
    assert client.get("/api/v1/ping").status_code == 429
    assert client.get("/api/v1/health").status_code == 200


def test_limit_resets_after_window():
    now = {"t": 0.0}
    client = TestClient(make_small_app(2, lambda: now["t"]))
    client.get("/api/v1/ping")
    client.get("/api/v1/ping")
    assert client.get("/api/v1/ping").status_code == 429
    now["t"] = 61.0
    assert client.get("/api/v1/ping").status_code == 200


def test_standard_security_headers():
    r = main_client.get("/api/v1/health")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["Referrer-Policy"] == "no-referrer"


def test_cors_allows_get_from_any_origin():
    r = main_client.get("/api/v1/version", headers={"Origin": "https://example.org"})
    assert r.headers["access-control-allow-origin"] == "*"


def test_cors_preflight_rejects_delete():
    r = main_client.options(
        "/api/v1/rules",
        headers={
            "Origin": "https://example.org",
            "Access-Control-Request-Method": "DELETE",
        },
    )
    assert r.status_code == 400
