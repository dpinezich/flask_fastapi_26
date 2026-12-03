"""Unit tests for NoteService.search: no HTTP, no FastAPI."""
import pytest
from app.models import NoteIn
from app.repositories import InMemoryNoteRepository
from app.services import DomainError, NoteService


def _seed_service():
    svc = NoteService(InMemoryNoteRepository())
    svc.create(NoteIn(title="Shopping", body="milk, bread"))
    svc.create(NoteIn(title="Holiday", body="book flights to Zurich"))
    svc.create(NoteIn(title="Work", body="review PRs"))
    return svc


def test_search_finds_by_title():
    svc = _seed_service()
    results = svc.search("Shopping")
    assert len(results) == 1
    assert results[0].title == "Shopping"


def test_search_is_case_insensitive():
    svc = _seed_service()
    assert len(svc.search("SHOPPING")) == 1
    assert len(svc.search("holiday")) == 1


def test_search_finds_by_body():
    svc = _seed_service()
    results = svc.search("zurich")
    assert len(results) == 1
    assert results[0].title == "Holiday"


def test_search_blank_query_raises():
    svc = _seed_service()
    with pytest.raises(DomainError, match="blank"):
        svc.search("   ")


def test_search_no_match_returns_empty():
    svc = _seed_service()
    assert svc.search("nonexistent") == []
