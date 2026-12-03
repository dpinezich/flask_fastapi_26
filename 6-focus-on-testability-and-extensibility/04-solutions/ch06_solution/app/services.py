"""Business logic: no HTTP, no frameworks."""
import os

from .models import Note, NoteIn
from .repositories import NoteRepository


class DomainError(Exception):
    pass


class NoteNotFound(DomainError):
    pass


# Upper limit for the in-memory store, configurable via the environment
# variable MAX_NOTES. The high default never kicks in during the chapter 7
# load test; tests pass a small value directly: NoteService(repo, max_notes=2).
MAX_NOTES = int(os.getenv("MAX_NOTES", "100000"))


class NoteService:
    def __init__(self, repo: NoteRepository, max_notes: int = MAX_NOTES):
        self._repo = repo
        self._max_notes = max_notes

    def create(self, payload: NoteIn) -> Note:
        if not payload.title.strip():
            raise DomainError("title cannot be blank")
        if len(self._repo.list()) >= self._max_notes:
            raise DomainError("note limit reached")
        return self._repo.add(Note(title=payload.title, body=payload.body))

    def get(self, note_id: int) -> Note:
        note = self._repo.get(note_id)
        if note is None:
            raise NoteNotFound(f"Note {note_id} not found")
        return note

    def list_all(self) -> list[Note]:
        return self._repo.list()

    def search(self, query: str) -> list[Note]:
        if not query.strip():
            raise DomainError("query cannot be blank")
        q = query.lower()
        return [
            n for n in self._repo.list()
            if q in n.title.lower() or q in n.body.lower()
        ]
