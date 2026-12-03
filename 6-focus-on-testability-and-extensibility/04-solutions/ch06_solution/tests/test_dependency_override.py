"""Stretch goal: replace the repository via app.dependency_overrides."""
from app.main import app, get_repo
from app.models import Note


class FakeEmptyRepo:
    def add(self, note: Note) -> Note:
        note.id = 1
        return note

    def get(self, note_id: int) -> Note | None:
        return None

    def list(self) -> list[Note]:
        return []


def test_list_uses_overridden_repo(client):
    client.post("/notes", json={"title": "Will be ignored", "body": ""})

    app.dependency_overrides[get_repo] = lambda: FakeEmptyRepo()
    try:
        r = client.get("/notes")
        assert r.status_code == 200
        assert r.json() == []
    finally:
        app.dependency_overrides.clear()
