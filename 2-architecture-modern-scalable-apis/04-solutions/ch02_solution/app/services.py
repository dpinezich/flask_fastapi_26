"""Business rules: no HTTP, no DB dialect, no framework types."""
from .models import Note, NoteIn
from .repositories import NoteRepository


class DomainError(Exception):
    """Raised when a business rule is violated."""


class NoteNotFound(DomainError):
    pass


MAX_NOTES = 100


class NoteService:
    def __init__(self, repo: NoteRepository):
        self._repo = repo

    @staticmethod
    def _check_title(payload: NoteIn) -> None:
        if not payload.title.strip():
            raise DomainError("title cannot be empty")

    def create(self, payload: NoteIn) -> Note:
        self._check_title(payload)
        if self._repo.count() >= MAX_NOTES:
            raise DomainError("note limit reached")
        return self._repo.add(Note(title=payload.title, body=payload.body))

    def get(self, note_id: int) -> Note:
        note = self._repo.get(note_id)
        if note is None:
            raise NoteNotFound(f"Note {note_id} not found")
        return note

    def list_all(self) -> list[Note]:
        return self._repo.list()

    def replace(self, note_id: int, payload: NoteIn) -> Note:
        """Stretch (PUT): replaces a note completely; calling it twice gives the same state."""
        self._check_title(payload)
        note = Note(title=payload.title, body=payload.body, id=note_id)
        if not self._repo.update(note):
            raise NoteNotFound(f"Note {note_id} not found")
        return note

    def delete(self, note_id: int) -> None:
        if not self._repo.delete(note_id):
            raise NoteNotFound(f"Note {note_id} not found")
