"""Your first test, filled in (slide "Your turn: your first test")."""
import pytest
from app.models import NoteIn
from app.repositories import InMemoryNoteRepository
from app.services import NoteNotFound, NoteService


def test_get_returns_created_note():
    service = NoteService(InMemoryNoteRepository())
    created = service.create(NoteIn(title="Groceries", body="Milk"))

    found = service.get(created.id)

    assert found.title == "Groceries"


def test_get_unknown_id_raises():
    service = NoteService(InMemoryNoteRepository())

    with pytest.raises(NoteNotFound):
        service.get(42)
