# Exercise — Chapter 6: Testability & extensibility

**Duration:** about 20 minutes

## Goal

You extend the Notes API with a search endpoint and write a
complete test pyramid (unit → integration → mock).

## Starting point

> 🧵 **Notes API, step 2.** This is the notes API you split into layers in chapter 2: same `Note`,
> same `NoteIn`/`NoteOut`, repository behind a `Protocol`. The only new part is the `/weather`
> endpoint for task 4.

You work in `03-exercises/starter/`. The app matches the example from
`02-examples/fastapi_tests/`, but without the search feature. The `client` fixture in
`tests/conftest.py` is in place, and you already turned `tests/test_first_unit.py` green during the
theory part. All packages are in the course venv; there is nothing to install.

Would you rather continue with your own code from chapter 2? That works for tasks 1–3: copy
`tests/conftest.py` across and adjust the import of `get_repo` (in your code it lives in
`app/dependencies.py`). For task 4 you need the `/weather` endpoint from the starter.

```bash
# in the course folder flask-fastapi-en-<version>/, course venv active
cd 6-focus-on-testability-and-extensibility/03-exercises/starter
python -m pytest                              # the two tests from test_first_unit.py
uvicorn app.main:app --reload --port 5510     # optional: http://127.0.0.1:5510/docs
```

## Task 1 — Feature: search

Add a method `search(query: str) -> list[Note]` to `app/services.py`
that searches **case-insensitively** for `query` in the title *or* body.
An empty query string should raise `DomainError("query cannot be blank")`.

Add an endpoint `GET /notes/search?q=...` to `app/main.py` that
calls the method and returns `422` on a `DomainError`.

> **Watch the route order:** Register `/notes/search` **before** the
> path parameter route `/notes/{note_id}` (the TODO comment in the starter
> marks the right place). Otherwise `{note_id}` catches the string
> `search` and every search ends in a `422`. Static routes always
> go before path parameter routes.

<details>
<summary>💡 Tip 1</summary>

The `search` method is almost a copy of `list_all`, just filtered. The endpoint is almost a copy of
`list_notes`, just with a query parameter `q: str` and the `try/except DomainError` from `create_note`.

</details>

<details>
<summary>💡 Tip 2</summary>

```python
# app/services.py
def search(self, query: str) -> list[Note]:
    q = query.strip().lower()
    if not q:
        raise DomainError("query cannot be blank")
    return [n for n in self._repo.list() if q in n.title.lower() or q in n.body.lower()]
```

```python
# app/main.py, where the TODO comment is
@app.get("/notes/search", response_model=list[NoteOut])
def search_notes(q: str, svc: NoteService = Depends(get_service)):
    try:
        notes = svc.search(q)
    except DomainError as e:
        raise HTTPException(422, str(e)) from e
    return [NoteOut(id=n.id, title=n.title, body=n.body) for n in notes]
```

</details>

## Task 2 — Unit tests

In `tests/test_search_unit.py`, write at least:

- `test_search_finds_by_title`
- `test_search_is_case_insensitive`
- `test_search_finds_by_body`
- `test_search_blank_query_raises`

**No `TestClient`, no HTTP**: only `NoteService` and
`InMemoryNoteRepository`.

<details>
<summary>💡 Tip 1</summary>

Same pattern as your first test in `tests/test_first_unit.py`: create the service with a fresh
repository, store a few notes with `service.create(NoteIn(...))`, then call `service.search(...)`.

</details>

<details>
<summary>💡 Tip 2</summary>

```python
def test_search_is_case_insensitive():
    service = NoteService(InMemoryNoteRepository())
    service.create(NoteIn(title="Groceries", body="Milk"))
    assert [n.title for n in service.search("GROCER")] == ["Groceries"]


def test_search_blank_query_raises():
    service = NoteService(InMemoryNoteRepository())
    with pytest.raises(DomainError):
        service.search("   ")
```

</details>

## Task 3 — Integration tests

In `tests/test_search_http.py`, write at least:

- `test_search_returns_matching_notes`
- `test_search_blank_returns_422`

Use the `client` fixture from `conftest.py`.

<details>
<summary>💡 Tip 1</summary>

A test function with a `client` parameter receives the fixture automatically. First create notes via
`client.post("/notes", json=...)`, then call `client.get("/notes/search", params={"q": ...})`.

</details>

<details>
<summary>💡 Tip 2</summary>

```python
def test_search_returns_matching_notes(client):
    client.post("/notes", json={"title": "Groceries", "body": "Milk"})
    client.post("/notes", json={"title": "Sport", "body": "Running"})
    r = client.get("/notes/search", params={"q": "milk"})
    assert r.status_code == 200
    assert [n["title"] for n in r.json()] == ["Groceries"]
```

</details>

## Task 4 — Mock an external API call

The `/weather` endpoint already exists. In
`tests/test_weather.py`, write a test that

- intercepts the call to `wttr.in` with `respx`,
- returns a fixed response `"+5°C"`,
- verifies that the endpoint returns `{"city": ..., "temp": "+5°C"}`.

<details>
<summary>💡 Tip 1</summary>

The slide "Mocking external HTTP calls" shows the pattern. The endpoint calls
`https://wttr.in/<city>?format=%t`. The simplest way is to register the route without the query
string; respx then only compares host and path.

</details>

<details>
<summary>💡 Tip 2</summary>

```python
import httpx
import respx


@respx.mock
def test_weather_is_mocked(client):
    respx.get("https://wttr.in/zurich").mock(return_value=httpx.Response(200, text="+5°C"))
    r = client.get("/weather", params={"city": "zurich"})
    assert r.json() == {"city": "zurich", "temp": "+5°C"}
```

</details>

## Stretch goal — dependency override

In a test, replace the repository via `app.dependency_overrides[get_repo]`
with a fake repository that always returns `[]`. Show that
`GET /notes` then returns `[]`, regardless of which notes were
created beforehand.

<details>
<summary>💡 Tip 1</summary>

`app.dependency_overrides` is a dict: the key is the **original function** `get_repo` (not its
result), the value is a function that returns the replacement. The `client` fixture in `conftest.py`
already does exactly that once.

</details>

<details>
<summary>💡 Tip 2</summary>

```python
from app.main import app, get_repo


class EmptyRepo:
    def add(self, note): return note
    def get(self, note_id): return None
    def list(self): return []


def test_override_returns_empty(client):
    client.post("/notes", json={"title": "Not shown"})
    app.dependency_overrides[get_repo] = lambda: EmptyRepo()
    assert client.get("/notes").json() == []
```

You do not have to clean up yourself: the fixture calls `app.dependency_overrides.clear()` after the test.

</details>

## Acceptance criteria

- `python -m pytest` runs green, and all new tests are counted.
- Unit tests do **not** need a `TestClient`.
- No test goes out to the real internet (respx must catch it).
- `NoteService.search` has no FastAPI or HTTP dependency.

## Tips

- The mock test does **not** need `pytest-asyncio`: write a normal
  sync test function. The `TestClient` drives the async app internally, and
  `respx` intercepts the httpx calls at the transport level.
- The `client` fixture plugs in a fresh `InMemoryNoteRepository` per test
  via `dependency_overrides`, so the tests stay isolated.
- To run only some tests: `python -m pytest -k search`.
