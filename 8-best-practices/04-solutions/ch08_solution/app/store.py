"""Very small in-memory store — chapter 4 uses SQLAlchemy; here we stay
minimal so the chapter stays focused on the cross-cutting concerns."""
from dataclasses import dataclass


@dataclass
class Note:
    id: int
    title: str
    body: str
    owner: str


class NoteStore:
    def __init__(self) -> None:
        self._items: dict[int, Note] = {}
        self._next = 1

    def add(self, title: str, body: str, owner: str) -> Note:
        note = Note(id=self._next, title=title, body=body, owner=owner)
        self._items[self._next] = note
        self._next += 1
        return note

    def get(self, note_id: int) -> Note | None:
        return self._items.get(note_id)

    def list(self) -> list[Note]:
        return list(self._items.values())

    def delete(self, note_id: int) -> bool:
        return self._items.pop(note_id, None) is not None


store = NoteStore()
