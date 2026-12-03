# Chapter 2 — Sample solution

Refactored notes API with clear layering.

> Course venv active; every `cd` starts from the course folder `flask-fastapi-en-<version>/`.

```
app/
├── models.py        # NoteIn, NoteOut, Note
├── repositories.py  # Protocol, InMemoryNoteRepository (incl. reset()), SqliteNoteRepository (stretch)
├── services.py      # NoteService + DomainError, NoteNotFound
├── dependencies.py  # _repo, get_repo, get_service (wiring)
├── routers.py       # HTTP ↔ service
└── main.py          # Composition root
test_api.py          # byte-identical to the starter; runs with both variants
test_stretch.py      # tests for PUT and SqliteNoteRepository
```

## Running it

```bash
cd 2-architecture-modern-scalable-apis/04-solutions/ch02_solution
uvicorn app.main:app --reload --port 5102
```

```bash
curl -s -X POST http://127.0.0.1:5102/notes \
  -H 'content-type: application/json' -d '{"title":"Hello","body":"World"}'
# {"id":1,"title":"Hello","body":"World"}
```

## Running the tests

```bash
cd 2-architecture-modern-scalable-apis/04-solutions/ch02_solution
pytest -v
```

## Key differences from the starter

| Starter | Sample solution |
|---------|--------|
| Storage as a module global | `InMemoryNoteRepository` |
| Business rules in the handler | `NoteService.create()` |
| `HTTPException` right in the middle | Router translates `DomainError` |
| Test has to reset global variables | Test calls the repo's public `reset()` method |

**`try/except` per route instead of `@app.exception_handler`:** with four routes, translating
directly in the handler is the easiest to read. As the number of routes grows, the central handler
from the slides (slide "Errors across layers") pays off; the domain exceptions stay the same.

## Stretch goal 1 — `PUT /notes/{id}`

- `NoteService.replace()` checks the same title rule as `create()` and calls `repo.update()`.
- `update()` is new in the Protocol and in both repositories; `False` → `NoteNotFound` → `404`.
- Idempotent: the same PUT twice gives the same state (`test_put_is_idempotent`).
- No upsert: the server assigns the IDs, so a PUT to an unknown ID creates nothing.

## Stretch goal 2 — `SqliteNoteRepository`

1. Class in `repositories.py`: the same methods as the Protocol, plus `reset()` for the test fixture.
2. **One** connection with `sqlite3.connect(path, check_same_thread=False)` and a `threading.Lock`:
   FastAPI runs `def` handlers in the thread pool; without the flag you get `ProgrammingError … thread`.
3. A file database (`"notes.db"`) for normal use. `":memory:"` only works because every call uses
   the same connection; with a new connection per call the database would be empty every time.
4. `dependencies.py`: `_repo = SqliteNoteRepository("notes.db")` instead of `InMemoryNoteRepository()`
   (the line is there, commented out).
5. **Service and router stay unchanged**: that is exactly the benefit of layering.
   `test_sqlite_repository_via_api` shows it: the same routes, with the repository swapped via
   `app.dependency_overrides[get_repo]`.

With SQLAlchemy the approach is the same; for `sqlite://` (in-memory) you need
`poolclass=StaticPool` there, so that all threads get the same connection (see chapters 4 and 6).
