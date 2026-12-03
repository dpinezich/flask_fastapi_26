"""Persistence layer: implementations can be swapped without touching services/routers."""
import sqlite3
import threading
from typing import Protocol

from .models import Note


class NoteRepository(Protocol):
    def add(self, note: Note) -> Note: ...
    def get(self, note_id: int) -> Note | None: ...
    def list(self) -> list[Note]: ...
    def update(self, note: Note) -> bool: ...
    def delete(self, note_id: int) -> bool: ...
    def count(self) -> int: ...


class InMemoryNoteRepository:
    def __init__(self) -> None:
        self._notes: dict[int, Note] = {}
        self._next_id = 1

    def reset(self) -> None:
        """Resets the store: public reset API for tests and demos."""
        self._notes.clear()
        self._next_id = 1

    def add(self, note: Note) -> Note:
        note.id = self._next_id
        self._notes[self._next_id] = note
        self._next_id += 1
        return note

    def get(self, note_id: int) -> Note | None:
        return self._notes.get(note_id)

    def list(self) -> list[Note]:
        return list(self._notes.values())

    def update(self, note: Note) -> bool:
        """Stretch (PUT): replaces an existing note, False if the ID does not exist."""
        if note.id not in self._notes:
            return False
        self._notes[note.id] = note
        return True

    def delete(self, note_id: int) -> bool:
        return self._notes.pop(note_id, None) is not None

    def count(self) -> int:
        return len(self._notes)


class SqliteNoteRepository:
    """Stretch: the same interface, data in a SQLite database.

    FastAPI runs `def` handlers in the thread pool, i.e. from changing threads.
    sqlite3 does not allow that by default (`ProgrammingError … thread`), hence
    a single connection with `check_same_thread=False` and a lock around it.
    Because every call uses the same connection, `":memory:"` works too (tests);
    a new connection per call would see an empty database every time with `":memory:"`.
    """

    def __init__(self, path: str = "notes.db") -> None:
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._lock = threading.Lock()
        with self._lock, self._conn:
            self._conn.execute(
                "CREATE TABLE IF NOT EXISTS notes ("
                " id INTEGER PRIMARY KEY AUTOINCREMENT,"
                " title TEXT NOT NULL,"
                " body TEXT NOT NULL)"
            )

    def reset(self) -> None:
        """Empties the table and resets the ID counter, like the in-memory repo."""
        with self._lock, self._conn:
            self._conn.execute("DELETE FROM notes")
            self._conn.execute("DELETE FROM sqlite_sequence WHERE name = 'notes'")

    def add(self, note: Note) -> Note:
        with self._lock, self._conn:
            cur = self._conn.execute(
                "INSERT INTO notes (title, body) VALUES (?, ?)", (note.title, note.body)
            )
        note.id = cur.lastrowid
        return note

    def get(self, note_id: int) -> Note | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT id, title, body FROM notes WHERE id = ?", (note_id,)
            ).fetchone()
        return None if row is None else Note(id=row[0], title=row[1], body=row[2])

    def list(self) -> list[Note]:
        with self._lock:
            rows = self._conn.execute("SELECT id, title, body FROM notes ORDER BY id").fetchall()
        return [Note(id=r[0], title=r[1], body=r[2]) for r in rows]

    def update(self, note: Note) -> bool:
        with self._lock, self._conn:
            cur = self._conn.execute(
                "UPDATE notes SET title = ?, body = ? WHERE id = ?",
                (note.title, note.body, note.id),
            )
        return cur.rowcount > 0

    def delete(self, note_id: int) -> bool:
        with self._lock, self._conn:
            cur = self._conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
        return cur.rowcount > 0

    def count(self) -> int:
        with self._lock:
            return self._conn.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
