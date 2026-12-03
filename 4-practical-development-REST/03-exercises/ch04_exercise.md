# Exercise — Chapter 4: Extend the CRUD API & build filters

**Duration:** tasks 1 and 2 during the theory part (5 + 7 min), then 25 minutes of exercise (tasks 3 and 4, the rest is stretch)
**Goal:** build an endpoint, a filter and a bulk operation yourself in a real todo API.
FastAPI is core; anyone who finishes builds the same in Flask.

> Course venv active; every `cd` starts from the course folder `flask-fastapi-en-<version>/`.

---

## Starting point

You work in the **starter**, not in `02-examples/`. The starter is a copy of the example app with
three pieces missing; the places are marked with `# TODO Task N`.

| Folder | Framework | Port | |
|---|---|---|---|
| `03-exercises/starter/fastapi_todos/` | FastAPI | 5331 | core |
| `03-exercises/starter/flask_todos/` | Flask | 5330 | stretch |

```bash
cd 4-practical-development-REST/03-exercises/starter/fastapi_todos
uvicorn app.main:app --reload --port 5331
```

**Self-check:** in the starter folder (second terminal, the server doesn't need to run) `pytest` checks
your solution. At the start the tests for the tasks are red, on purpose. Green = done.

```bash
cd 4-practical-development-REST/03-exercises/starter/fastapi_todos
python -m pytest              # all
python -m pytest -k get       # task 2 only
python -m pytest -k test_q    # task 3 only
python -m pytest -k bulk      # task 4 only
```

---

## Task 1 — Reading: the filter by priority (during the theory part, 5 min)

The starter already supports `GET /todos?priority=3`. **You don't implement anything, you read:**

1. Start the FastAPI starter (see above) and open <http://127.0.0.1:5331/docs>.
2. Open `app/routers/todos.py` and `app/services/todo_service.py` in the FastAPI starter and
   `app/blueprints/todos.py` in the Flask starter.
3. Answer for yourself:
   - Where is the parameter **validated** (range 1–5)?
   - Where is the filter applied to the **query**?
   - How does this differ between Flask and FastAPI?

```bash
curl -s "http://127.0.0.1:5331/todos?priority=3"
curl -s "http://127.0.0.1:5331/todos?priority=99"   # → 422
```

> The point: you have followed the path *query → validation → service → DB* yourself once before you extend it.

---

## Task 2 — `GET /todos/{todo_id}` with 404 (live coding, 7 min)

The instructor first types the endpoint in Flask (slide "CRUD — Flask live"). Then **you** type it in
the FastAPI starter, at `# TODO Task 2` in `app/routers/todos.py`:

- `GET /todos/{todo_id}` returns the todo as `TodoOut`
- unknown ID → **404** with a message that names the ID
- The service already has `get()`; it raises `TodoNotFound` if the ID doesn't exist

```bash
curl -s -i http://127.0.0.1:5331/todos/999    # → 404
python -m pytest -k get                       # green?
```

<details>
<summary>💡 Tip 1</summary>

`patch_todo` right below the TODO does almost the same: call the service, catch `TodoNotFound`,
translate it into `HTTPException(404, ...)`. Just without a body.

</details>

<details>
<summary>💡 Tip 2</summary>

```python
@router.get("/{todo_id}", response_model=TodoOut)
def get_todo(todo_id: int, db: Session = Depends(get_db)):
    try:
        return TodoService(db).get(todo_id)
    except TodoNotFound as e:
        ...
```

</details>

---

## Task 3 — Title search filter `?q=`

Build a search filter:

```
GET /todos?q=milk
```

- Returns all todos whose `title` contains the search term as a **substring**, **case-insensitive** ("Buy milk" matches `?q=milk` and `?q=MILK`)
- Without `q` → all todos (existing behaviour stays unchanged)
- Empty `q` (`?q=`) → 422
- `q` can be **combined** with the existing filters (AND semantics): `GET /todos?q=milk&done=false`
- Two places: the query parameter in the router, the filter in the service (`# TODO Task 3`)

```bash
curl -s "http://127.0.0.1:5331/todos?q=MILK&done=false"
python -m pytest -k test_q
```

<details>
<summary>💡 Tip 1</summary>

The router gets one more parameter, just like `priority`: `Query(default=None, ...)`. `Query` has an
argument for "at least one character". In the service every filter only appends another `.where()`,
which is why the AND semantics come for free.

</details>

<details>
<summary>💡 Tip 2</summary>

SQLAlchemy has a ready-made method for "contains, case-insensitive":
`Todo.title.icontains(q, autoescape=True)`. Without `autoescape=True`, a `%` in the search term would
be a wildcard, and `?q=%` would match everything.

</details>

<details>
<summary>💡 Tip 3</summary>

```python
# Router
q: str | None = Query(default=None, min_length=1),
...
return TodoService(db).list_todos(done=done, priority=priority, q=q)

# Service
def list_todos(self, done=None, priority=None, q: str | None = None) -> list[Todo]:
    ...
    if q is not None:
        stmt = stmt.where(Todo.title.icontains(q, autoescape=True))
```

</details>

> **Try two edge cases:** create "Meet at the café" and search for
> `curl -s --get http://127.0.0.1:5331/todos --data-urlencode "q=CAFÉ"`: no match.
> SQLite only folds upper/lower case for ASCII letters; PostgreSQL gets it right.
> And `?q=%`: without `autoescape=True` (or with `ilike(f"%{q}%")`), `%` is a wildcard
> and matches everything.

---

## Task 4 — Bulk update

Build a new endpoint:

```
POST /todos/bulk-done
body: {"ids": [1, 3, 7]}
response: {"updated": 3}
```

- Sets `done=true` for all given IDs
- IDs that don't exist are **ignored** (not counted in `updated`)
- Empty list `{"ids": []}` → 422
- Three places: schemas, service, router (`# TODO Task 4`)

```bash
curl -s -X POST http://127.0.0.1:5331/todos/bulk-done \
  -H 'content-type: application/json' -d '{"ids": [1, 2, 999]}'
python -m pytest -k bulk
```

<details>
<summary>💡 Tip 1</summary>

Schemas: `BulkDoneIn` with `ids: list[int]` and `Field(min_length=1)` (that turns the empty list into a
422), `BulkDoneOut` with `updated: int`. In the router, `payload: BulkDoneIn` as a parameter, like
`TodoIn` in `create_todo`.

</details>

<details>
<summary>💡 Tip 2</summary>

Instead of loading each todo one by one: **one** `UPDATE` statement.
`update(Todo).where(Todo.id.in_(ids)).values(done=True)` (import `from sqlalchemy import update`),
run it with `self.db.execute(...)`, commit. `result.rowcount` is the number of affected rows.

</details>

<details>
<summary>💡 Tip 3</summary>

```python
# Service
def bulk_done(self, ids: list[int]) -> int:
    result = self.db.execute(update(Todo).where(Todo.id.in_(ids)).values(done=True))
    self.db.commit()
    return result.rowcount

# Router, BEFORE the routes with /{todo_id}
@router.post("/bulk-done", response_model=BulkDoneOut)
def bulk_done(payload: BulkDoneIn, db: Session = Depends(get_db)):
    return BulkDoneOut(updated=TodoService(db).bulk_done(payload.ids))
```

</details>

> **Note on `rowcount`:** SQLAlchemy's `result.rowcount` counts **matched rows**, not only rows that were actually *changed*. If a todo with `done=true` is set to `done=true` again, depending on the DB driver that still counts as "matched". That's fine for our teaching purposes. In a production API you would either count the IDs explicitly instead of using `rowcount`, or add a `WHERE done = false`.

---

## Stretch goals

- **Flask:** the same tasks 2–4 in the Flask starter `starter/flask_todos/` (port 5330), with the same
  self-check (`python -m pytest` in the Flask starter). For task 2, take the code from the slide
  "CRUD — Flask live". Note: Flask doesn't validate query parameters by itself; you make `?q=` → 422 with `abort(422, ...)`.
- **Smoke test:** a shell script `smoke.sh` (base URL as the argument) that creates two todos, counts the
  list, applies bulk-done and checks that both are `done=true`. With **real assertions**: the script aborts
  with an exit code ≠ 0 on failure:
  ```bash
  [ "$UPDATED" -eq 2 ] || { echo "FAIL: expected 2, got $UPDATED"; exit 1; }
  ```
  Counting works with `jq 'length'` or, without jq, with Python:
  `python -c 'import json, sys; print(len(json.load(sys.stdin)))'`. On Windows, the script runs in Git Bash.
- **Keyset pagination:** `GET /todos?after_id=N&limit=M`, in the service, so that `q` and the other filters still apply
- **Tags:** add `tags: list[str]` to the model and allow `?tag=urgent`
- Look at the Swagger UI (`/docs`) to see how the docs update automatically with `q` and the new endpoint

---

## Sample solution

`04-solutions/ch04_solution/`: both apps runnable (the starter with its TODOs filled in), the same tests
as in the starter plus `test_stretch.py` (keyset), and `smoke.sh`.
