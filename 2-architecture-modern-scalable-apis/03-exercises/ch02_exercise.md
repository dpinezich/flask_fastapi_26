# Exercise — Chapter 2: Refactor into layers

**Duration:** task 1 about 5 minutes during the theory part (after the slide "Measurable benefits"), tasks 2–3 about 25 minutes
**Goal:** Turn a flat API into a layered architecture without breaking the tests.

> Course venv active; every `cd` starts from the course folder `flask-fastapi-en-<version>/`.

---

## Starting point

`starter/app.py` contains a **notes API** (~60 lines), all in one file:

- Routing
- Business rules (empty title, max. 100 notes)
- In-memory storage

> **Note:** The demos in this chapter deliberately use a different domain (orders) from the exercise (notes): same architecture, different example. That way you see that the pattern does not depend on the specific business domain.

`starter/test_api.py` contains the tests. They are green with the flat `app.py` and **must stay green after the refactor.**

```bash
cd 2-architecture-modern-scalable-apis/03-exercises/starter
pytest -v
```

---

## Task 1 — Mark the layers (5 min, during the theory part)

In `starter/app.py`, put a comment after each line or block saying which layer it belongs to:

- `# R` = router (HTTP: route, status code, `HTTPException`)
- `# S` = service (business rule)
- `# Repo` = repository (storage)

Lines that mix two layers get both markers, e.g. `# S + R`. Leave the comments in place;
they are your map for task 2.

<details>
<summary>💡 Tip 1</summary>

Ask for each line: would it change if (a) HTTP became a command-line tool → router,
(b) the business rule changed → service, (c) the dict became a database → repository?

</details>

<details>
<summary>💡 Tip 2</summary>

`create_note` contains all three: the check `note.title.strip()` and the limit of 100 are `# S`,
the `raise HTTPException(...)` next to them is `# R`, `_next_id` and `_notes[nid] = ...` are `# Repo`.

</details>

## Task 2 — Split it up (about 20 min)

Split `starter/` into the following layout:

```
starter/
├── app/
│   ├── __init__.py
│   ├── models.py          # NoteIn, NoteOut, Note (domain)
│   ├── repositories.py    # InMemoryNoteRepository
│   ├── services.py        # NoteService (business rules)
│   ├── dependencies.py    # _repo, get_repo, get_service (wiring)
│   ├── routers.py         # HTTP endpoints (thin)
│   └── main.py            # Composition root: app = create_app()
└── test_api.py            # unchanged
```

Delete (or rename) the old `app.py` afterwards: the package `app/` takes precedence on import.

<details>
<summary>💡 Tip 1</summary>

Start with the files that depend on nothing: `models.py`, then `repositories.py`, then `services.py`.
Only at the end `dependencies.py`, `routers.py` and `main.py`. For comparison,
`02-examples/layered_fastapi/` helps: same structure, different domain (orders).

</details>

<details>
<summary>💡 Tip 2</summary>

The service gets the repository in its constructor and raises its own errors:

```python
class DomainError(Exception): ...
class NoteNotFound(DomainError): ...

class NoteService:
    def __init__(self, repo):
        self._repo = repo

    def create(self, payload: NoteIn) -> Note:
        if not payload.title.strip():
            raise DomainError("title cannot be empty")
        ...
```

The router catches the errors and translates them: `NoteNotFound` → `HTTPException(status_code=404, ...)`,
`DomainError` → 422. Catch `NoteNotFound` first; it is a subclass.

</details>

<details>
<summary>💡 Tip 3</summary>

`app/dependencies.py` wires everything together:

```python
from fastapi import Depends

from .repositories import InMemoryNoteRepository
from .services import NoteService

_repo = InMemoryNoteRepository()


def get_repo() -> InMemoryNoteRepository:
    return _repo


def get_service(repo: InMemoryNoteRepository = Depends(get_repo)) -> NoteService:
    return NoteService(repo)
```

In the router, add `svc: NoteService = Depends(get_service)` as a parameter.

</details>

Make sure that:

- The **router** only knows the service: no DB queries, no business rules
- The **service** contains the business rules (no `HTTPException`)
- The **repository** only takes care of storage, including a public `reset()` method
- **Domain errors** are their own exception class, translated into `HTTPException` by the router
- **The repository singleton is called `_repo` and lives in `app/dependencies.py`**
  (`_repo = InMemoryNoteRepository()`). The test fixture looks for exactly this name and calls
  `_repo.reset()`; if it is missing, the fixture stops with a message that says so.

## Task 3 — Green tests (about 5 min)

```bash
cd 2-architecture-modern-scalable-apis/03-exercises/starter
pytest -v
```

All 6 tests green, `test_api.py` unchanged.

<details>
<summary>💡 Tip 1</summary>

Common causes of red tests: the old `app.py` is still next to the package (rename or delete it),
`__init__.py` is missing in `app/`, or the singleton is not called `_repo`. The fixture's error message
says what is missing.

</details>

---

## Stretch goals

- Add a `PUT /notes/{id}` that fully replaces a note. Pay attention to **idempotency**:
  the same request twice, the same state. Unknown ID → `404`.
- Write a second implementation of the repository protocol (`SqliteNoteRepository`) that works with a
  real SQLite file, and swap it in via `dependencies.py`. Service and router must **not** change.
  Careful: FastAPI calls `def` handlers from different threads; `sqlite3` needs
  `check_same_thread=False` for that.

---

## Tips

- The tests reset the state via `_repo.reset()`. You don't need `app.dependency_overrides` here, but it is the official way to replace whole dependencies (e.g. a service factory) with fakes in tests (more on this in chapter 6).
- Common mistake: `HTTPException` in the service. → It belongs in the router.
- When splitting: create all the files first, then **move** the code, don't rewrite it.
