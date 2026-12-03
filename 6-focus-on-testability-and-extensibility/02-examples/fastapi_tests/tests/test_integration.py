"""Integration tests: exercise the HTTP layer through the TestClient."""


def test_create_and_get_roundtrip(client):
    r = client.post("/notes", json={"title": "Hello", "body": "World"})
    assert r.status_code == 201
    note_id = r.json()["id"]

    r = client.get(f"/notes/{note_id}")
    assert r.status_code == 200
    assert r.json() == {"id": note_id, "title": "Hello", "body": "World"}


def test_create_blank_title_returns_422(client):
    r = client.post("/notes", json={"title": "   ", "body": ""})
    assert r.status_code == 422
    assert "blank" in r.json()["detail"]


def test_get_missing_returns_404(client):
    r = client.get("/notes/999")
    assert r.status_code == 404


def test_list_returns_created_notes(client):
    for i in range(3):
        client.post("/notes", json={"title": f"Note {i}", "body": ""})
    r = client.get("/notes")
    assert r.status_code == 200
    assert len(r.json()) == 3


def test_payload_missing_title_returns_422(client):
    r = client.post("/notes", json={"body": "no title"})
    assert r.status_code == 422
