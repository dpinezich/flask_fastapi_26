"""Persistence layer: Protocol + in-memory implementation."""
from typing import Protocol

from .models import Note


class NoteRepository(Protocol):
    def add(self, note: Note) -> Note: ...
    def get(self, note_id: int) -> Note | None: ...
    def list(self) -> list[Note]: ...


class InMemoryNoteRepository:
    def __init__(self) -> None:
        self._store: dict[int, Note] = {}
        self._next_id = 1

    def add(self, note: Note) -> Note:
        note.id = self._next_id
        self._store[self._next_id] = note
        self._next_id += 1
        return note

    def get(self, note_id: int) -> Note | None:
        return self._store.get(note_id)

    def list(self) -> list[Note]:
        return list(self._store.values())
