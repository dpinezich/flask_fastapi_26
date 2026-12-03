"""Tests for the stretch goals: PUT /notes/{id} and SqliteNoteRepository."""
import pytest
from app.dependencies import _repo, get_repo
from app.main import app
from app.models import Note
from app.repositories import SqliteNoteRepository
from fastapi.testclient import TestClient


@pytest.fixture()
def client():
    _repo.reset()
    return TestClient(app)


def test_put_replaces_note(client):
    nid = client.post("/notes", json={"title": "Old", "body": "a"}).json()["id"]
    r = client.put(f"/notes/{nid}", json={"title": "New", "body": "n"})
    assert r.status_code == 200
    assert client.get(f"/notes/{nid}").json() == {"id": nid, "title": "New", "body": "n"}


def test_put_is_idempotent(client):
    nid = client.post("/notes", json={"title": "A", "body": "1"}).json()["id"]
    first = client.put(f"/notes/{nid}", json={"title": "B", "body": "2"}).json()
    second = client.put(f"/notes/{nid}", json={"title": "B", "body": "2"}).json()
    assert first == second
    assert len(client.get("/notes").json()) == 1


def test_put_missing_note(client):
    r = client.put("/notes/999", json={"title": "X", "body": "y"})
    assert r.status_code == 404


def test_put_empty_title_rejected(client):
    nid = client.post("/notes", json={"title": "A", "body": "1"}).json()["id"]
    r = client.put(f"/notes/{nid}", json={"title": "   ", "body": "1"})
    assert r.status_code == 422


def test_sqlite_repository_via_api(tmp_path):
    """Same routes, different repository; service and router unchanged."""
    repo = SqliteNoteRepository(str(tmp_path / "notes.db"))
    app.dependency_overrides[get_repo] = lambda: repo
    try:
        client = TestClient(app)
        nid = client.post("/notes", json={"title": "Hi", "body": "B"}).json()["id"]
        assert client.get(f"/notes/{nid}").json()["title"] == "Hi"
        assert client.put(f"/notes/{nid}", json={"title": "Ho", "body": "B"}).status_code == 200
        assert client.delete(f"/notes/{nid}").status_code == 204
        assert client.get(f"/notes/{nid}").status_code == 404
    finally:
        app.dependency_overrides.clear()


def test_sqlite_repository_persists_in_file(tmp_path):
    path = str(tmp_path / "notes.db")
    SqliteNoteRepository(path).add(Note(title="T", body="B"))
    assert [n.title for n in SqliteNoteRepository(path).list()] == ["T"]


def test_sqlite_repository_in_memory_and_reset():
    repo = SqliteNoteRepository(":memory:")
    repo.add(Note(title="A", body="1"))
    assert repo.count() == 1
    repo.reset()
    assert repo.count() == 0
    assert repo.add(Note(title="B", body="2")).id == 1
