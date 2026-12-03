"""Wiring layer: provides FastAPI dependencies for the HTTP layer."""
from fastapi import Depends

from .repositories import InMemoryNoteRepository, NoteRepository
from .services import NoteService

_repo = InMemoryNoteRepository()
# Stretch: SQLite instead of in-memory; service and router stay unchanged.
# Add SqliteNoteRepository to the import, then:
# _repo = SqliteNoteRepository("notes.db")


def get_repo() -> NoteRepository:
    return _repo


def get_service(repo: NoteRepository = Depends(get_repo)) -> NoteService:
    return NoteService(repo)
