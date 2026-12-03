"""Tests for the JWT-protected endpoints."""
import pytest
from app.main import app
from app.store import store
from fastapi.testclient import TestClient


@pytest.fixture()
def client():
    store._items.clear()
    store._next = 1
    return TestClient(app)


def _login(client) -> str:
    r = client.post("/token", data={"username": "alice", "password": "wonderland"})
    assert r.status_code == 200
    return r.json()["access_token"]


def test_list_is_public(client):
    assert client.get("/v2/notes").status_code == 200


def test_create_requires_auth(client):
    r = client.post("/v2/notes", json={"title": "x", "body": ""})
    assert r.status_code == 401


def test_create_with_token(client):
    token = _login(client)
    r = client.post(
        "/v2/notes",
        json={"title": "x", "body": "y"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 201
    assert r.json()["owner"] == "alice"


def test_patch_requires_auth(client):
    r = client.patch("/v2/notes/1", json={"title": "new"})
    assert r.status_code == 401


def test_patch_with_token(client):
    token = _login(client)
    headers = {"Authorization": f"Bearer {token}"}
    client.post("/v2/notes", json={"title": "x", "body": "y"}, headers=headers)
    r = client.patch("/v2/notes/1", json={"title": "new"}, headers=headers)
    assert r.status_code == 200
    assert r.json()["title"] == "new"
    assert r.json()["body"] == "y"  # not sent → unchanged


def test_bad_credentials(client):
    r = client.post("/token", data={"username": "alice", "password": "wrong"})
    assert r.status_code == 401
    assert r.headers["WWW-Authenticate"] == "Bearer"


def test_v1_has_deprecation_header(client):
    r = client.get("/v1/notes")
    assert r.headers["Deprecation"] == "@1798761600"  # RFC 9745
    assert "sunset" in {k.lower() for k in r.headers}


def test_request_id_is_echoed(client):
    r = client.get("/v2/notes", headers={"X-Request-ID": "trace-42"})
    assert r.headers["X-Request-ID"] == "trace-42"


def test_metrics_endpoint_exposes_counters(client):
    client.get("/v2/notes")
    r = client.get("/metrics")
    assert r.status_code == 200
    assert b"http_requests_total" in r.content


def test_metrics_without_redirect(client):
    # TestClient follows redirects – a mount (307 → /metrics/) would go unnoticed.
    r = client.get("/metrics", follow_redirects=False)
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/plain")


def test_cors_preflight_allows_frontend(client):
    r = client.options(
        "/v2/notes",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization",
        },
    )
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == "http://localhost:3000"
