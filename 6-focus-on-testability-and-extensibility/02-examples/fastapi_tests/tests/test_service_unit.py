"""Unit tests: fast, no HTTP, no DB."""
import pytest
from app.models import NoteIn
from app.repositories import InMemoryNoteRepository
from app.services import DomainError, NoteNotFound, NoteService


def test_create_rejects_blank_title():
    svc = NoteService(InMemoryNoteRepository())
    with pytest.raises(DomainError, match="blank"):
        svc.create(NoteIn(title="   ", body=""))


def test_create_returns_note_with_id():
    svc = NoteService(InMemoryNoteRepository())
    n = svc.create(NoteIn(title="A", body=""))
    assert n.id == 1
    assert n.title == "A"


def test_get_missing_raises():
    svc = NoteService(InMemoryNoteRepository())
    with pytest.raises(NoteNotFound):
        svc.get(999)


def test_list_returns_all():
    svc = NoteService(InMemoryNoteRepository())
    for i in range(3):
        svc.create(NoteIn(title=f"Note {i}", body=""))
    assert len(svc.list_all()) == 3


def test_create_rejects_when_limit_reached():
    # Limit injected via the constructor, so there is no need to
    # monkeypatch the environment variable MAX_NOTES.
    svc = NoteService(InMemoryNoteRepository(), max_notes=2)
    svc.create(NoteIn(title="A", body=""))
    svc.create(NoteIn(title="B", body=""))
    with pytest.raises(DomainError, match="limit"):
        svc.create(NoteIn(title="C", body=""))
