"""Tests: they must stay green, unchanged, after the refactoring."""
import importlib

import pytest
from fastapi.testclient import TestClient


def _import(name: str):
    """Imports a module; returns None if exactly this module is missing."""
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as e:
        if e.name == name:
            return None
        raise


@pytest.fixture()
def client():
    pkg = importlib.import_module("app")

    # Flat variant (`app.py`): reset the module globals.
    if hasattr(pkg, "_notes"):
        pkg._notes.clear()
        pkg._next_id = 1
        return TestClient(pkg.app)

    # Layered variant (`app/`): app from main.py, repository singleton `_repo`.
    main = _import("app.main")
    if main is None or not hasattr(main, "app"):
        pytest.fail("app/main.py is missing or does not define `app = create_app()`.")
    repo = None
    for module in (_import("app.dependencies"), main):
        repo = getattr(module, "_repo", None) if module else None
        if repo is not None:
            break
    if repo is None:
        pytest.fail(
            "No repository singleton found: the tests expect "
            "`_repo = InMemoryNoteRepository()` in app/dependencies.py."
        )
    if not callable(getattr(repo, "reset", None)):
        pytest.fail(f"{type(repo).__name__} needs a public reset() method.")
    repo.reset()
    return TestClient(main.app)


def test_create_note(client):
    r = client.post("/notes", json={"title": "Hello", "body": "World"})
    assert r.status_code == 201
    assert r.json()["title"] == "Hello"


def test_get_note(client):
    r1 = client.post("/notes", json={"title": "Hi", "body": "B"})
    nid = r1.json()["id"]
    r2 = client.get(f"/notes/{nid}")
    assert r2.status_code == 200
    assert r2.json()["id"] == nid


def test_get_missing_note(client):
    r = client.get("/notes/999")
    assert r.status_code == 404


def test_empty_title_rejected(client):
    r = client.post("/notes", json={"title": "   ", "body": "x"})
    assert r.status_code == 422


def test_list_notes(client):
    client.post("/notes", json={"title": "A", "body": "1"})
    client.post("/notes", json={"title": "B", "body": "2"})
    r = client.get("/notes")
    assert r.status_code == 200
    assert len(r.json()) == 2


def test_delete_note(client):
    r1 = client.post("/notes", json={"title": "X", "body": "y"})
    nid = r1.json()["id"]
    r2 = client.delete(f"/notes/{nid}")
    assert r2.status_code == 204
    r3 = client.get(f"/notes/{nid}")
    assert r3.status_code == 404
