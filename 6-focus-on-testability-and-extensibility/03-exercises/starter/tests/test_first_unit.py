"""Your first test (slide "Your turn: your first test", 4 min).

Fill in the two gaps `...` and run `python -m pytest` in the starter folder.
Two green tests = done. No TestClient, no HTTP: only service and repository.
"""
import pytest
from app.models import NoteIn
from app.repositories import InMemoryNoteRepository
from app.services import NoteNotFound, NoteService


def test_get_returns_created_note():
    service = NoteService(InMemoryNoteRepository())
    created = service.create(NoteIn(title="Groceries", body="Milk"))

    found = ...  # TODO: fetch the note by its ID with service.get(...)

    assert found.title == "Groceries"


def test_get_unknown_id_raises():
    service = NoteService(InMemoryNoteRepository())

    with pytest.raises(...):  # TODO: which exception does get() raise for an unknown ID?
        service.get(42)
