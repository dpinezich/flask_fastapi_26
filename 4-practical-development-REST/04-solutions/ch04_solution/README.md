# Chapter 4 — Sample solution

> Course venv active; every `cd` starts from the course folder `flask-fastapi-en-<version>/`.

Two runnable apps: the starters from `03-exercises/starter/` with their TODOs filled in (tasks 2–4)
plus the stretch goals keyset pagination and smoke test. Below are only the **changes** compared with the
starter, so you can compare them with your own solution. FastAPI was core, Flask is a stretch goal.

| Folder | Framework | Port | Tests |
|---|---|---|---|
| `fastapi_todos/` | FastAPI | 5321 | `test_todos.py` (= starter), `test_stretch.py` |
| `flask_todos/` | Flask | 5320 | `test_todos.py` (= starter), `test_stretch.py` |
| `smoke.sh` | both | – | stretch smoke test, base URL as the argument |

```bash
# Terminal 1 — Flask
cd 4-practical-development-REST/04-solutions/ch04_solution/flask_todos
flask --app wsgi:app run --port 5320

# Terminal 2 — FastAPI
cd 4-practical-development-REST/04-solutions/ch04_solution/fastapi_todos
uvicorn app.main:app --port 5321

# Terminal 3 — smoke test against both
cd 4-practical-development-REST/04-solutions/ch04_solution
./smoke.sh http://127.0.0.1:5320
./smoke.sh http://127.0.0.1:5321

# Tests (no running server needed), in each app folder
python -m pytest
```

## Task 2 — `GET /todos/{todo_id}` with 404 (live coding)

### FastAPI — `app/routers/todos.py`

```python
@router.get("/{todo_id}", response_model=TodoOut)
def get_todo(todo_id: int, db: Session = Depends(get_db)):
    try:
        return TodoService(db).get(todo_id)
    except TodoNotFound as e:
        raise HTTPException(404, str(e)) from e
```

### Flask — `app/blueprints/todos.py`

```python
@bp.get("/<int:todo_id>")
def get_todo(todo_id: int):
    try:
        todo = TodoService.get(todo_id)
    except TodoNotFound as e:
        abort(404, description=str(e))
    return jsonify(todo.to_dict())
```

The service raises a domain exception (`TodoNotFound`), the router or view translates it into
HTTP 404. Thanks to the error handler, Flask returns the error as JSON too.

## Task 3 — Title search filter `?q=`

### Changes in FastAPI

#### `app/services/todo_service.py` (add signature + filter)

```python
def list_todos(
    self,
    done: bool | None = None,
    priority: int | None = None,
    q: str | None = None,
) -> list[Todo]:
    stmt = select(Todo)
    if done is not None:
        stmt = stmt.where(Todo.done == done)
    if priority is not None:
        stmt = stmt.where(Todo.priority == priority)
    if q is not None:
        stmt = stmt.where(Todo.title.icontains(q, autoescape=True))
    return list(self.db.scalars(stmt.order_by(Todo.id.asc())))
```

#### `app/routers/todos.py` (add the parameter)

```python
@router.get("", response_model=list[TodoOut])
def list_todos(
    done: bool | None = None,
    priority: int | None = Query(default=None, ge=1, le=5),
    q: str | None = Query(default=None, min_length=1),
    db: Session = Depends(get_db),
):
    return TodoService(db).list_todos(done=done, priority=priority, q=q)
```

### Changes in Flask

#### `app/services.py` (add signature + filter)

```python
@staticmethod
def list_todos(
    done: bool | None = None,
    priority: int | None = None,
    q: str | None = None,
) -> list[Todo]:
    stmt = select(Todo)
    if done is not None:
        stmt = stmt.where(Todo.done == done)
    if priority is not None:
        stmt = stmt.where(Todo.priority == priority)
    if q is not None:
        stmt = stmt.where(Todo.title.icontains(q, autoescape=True))
    return list(db.session.scalars(stmt.order_by(Todo.id.asc())))
```

#### `app/blueprints/todos.py` (add the parameter)

```python
@bp.get("")
def list_todos():
    done = request.args.get("done", type=lambda v: v.lower() == "true")
    priority = request.args.get("priority", type=int)
    q = request.args.get("q")
    if priority is not None and not (1 <= priority <= 5):
        abort(422, description="priority must be in 1..5")
    if q == "":
        abort(422, description="q must not be empty")  # like min_length=1 in FastAPI
    todos = TodoService.list_todos(done=done, priority=priority, q=q)
    return jsonify([t.to_dict() for t in todos])
```

> **AND semantics for free:** because every filter just appends another `.where()`,
> `?q=milk&done=false` is automatically an AND combination.

> **`icontains(q, autoescape=True)` instead of `ilike(f"%{q}%")`:** with `ilike`, `?q=%`
> would be a wildcard and match everything; `autoescape=True` turns `%` and `_` into ordinary
> characters. On SQLite both fold **ASCII** only: `?q=MILK` finds "Buy milk", but `?q=CAFÉ`
> does not find "Meet at the café". PostgreSQL gets this right (`ILIKE` with a suitable collation).

## Task 4 — Bulk done

### Changes in FastAPI

#### `app/schemas.py` (add)

```python
class BulkDoneIn(BaseModel):
    ids: list[int] = Field(min_length=1)


class BulkDoneOut(BaseModel):
    updated: int
```

#### `app/services/todo_service.py` (add, import `update`)

```python
from sqlalchemy import select, update


def bulk_done(self, ids: list[int]) -> int:
    stmt = update(Todo).where(Todo.id.in_(ids)).values(done=True)
    result = self.db.execute(stmt)
    self.db.commit()
    return result.rowcount
```

> **Why `list_todos` and not `list`?** If the method were called `list`, then from that point on
> `list` in the class body would be the method. `ids: list[int]` in `bulk_done` is evaluated when
> the class is loaded and crashes on Python 3.11–3.13 with
> `TypeError: 'function' object is not subscriptable` (from 3.14, annotations are evaluated lazily,
> which is why it doesn't show up there).

#### `app/routers/todos.py` (add)

```python
@router.post("/bulk-done", response_model=BulkDoneOut)
def bulk_done(payload: BulkDoneIn, db: Session = Depends(get_db)):
    updated = TodoService(db).bulk_done(payload.ids)
    return BulkDoneOut(updated=updated)
```

### Changes in Flask

#### `app/schemas.py` (add)

```python
class BulkDoneIn(BaseModel):
    ids: list[int] = Field(min_length=1)
```

#### `app/services.py` (add, import `update`)

```python
@staticmethod
def bulk_done(ids: list[int]) -> int:
    stmt = update(Todo).where(Todo.id.in_(ids)).values(done=True)
    result = db.session.execute(stmt)
    db.session.commit()
    return result.rowcount
```

#### `app/blueprints/todos.py` (add)

```python
@bp.post("/bulk-done")
def bulk_done():
    try:
        payload = BulkDoneIn.model_validate(request.get_json(silent=True) or {})
    except ValidationError as e:
        return _validation_error(e)
    updated = TodoService.bulk_done(payload.ids)
    return jsonify({"updated": updated})
```

## Stretch — Smoke test

See `smoke.sh`. It only needs `curl` and Python from the course venv; `jq` is used if it is
installed. The core lines:

```bash
ID1=$(curl -sf -X POST "$BASE/todos" -H 'content-type: application/json' \
    -d "{\"title\": \"Buy milk $RUN\", \"priority\": 3}" | json '["id"]')
...
UPDATED=$(curl -sf -X POST "$BASE/todos/bulk-done" -H 'content-type: application/json' \
    -d "{\"ids\": [$ID1, $ID2]}" | json '["updated"]')
[ "$UPDATED" -eq 2 ] || fail "expected updated=2, got $UPDATED"
```

- `curl -f` aborts on HTTP errors, and `set -euo pipefail` turns that into an exit code ≠ 0.
- `$RUN` (timestamp + PID) in the title: the script still holds on a second run against the same DB.
- `--get --data-urlencode "q=CAFÉ …"` encodes accents and spaces correctly.

## Stretch — Keyset pagination

`GET /todos?after_id=N&limit=M` belongs in the **service**, not in the router; otherwise the
other filters get lost. `list_todos()` gets two more parameters:

```python
def list_todos(self, done=None, priority=None, q=None,
               after_id: int | None = None, limit: int | None = None) -> list[Todo]:
    stmt = select(Todo)
    ...                                   # done, priority, q as above
    if after_id is not None:
        stmt = stmt.where(Todo.id > after_id)
    stmt = stmt.order_by(Todo.id.asc())
    if limit is not None:
        stmt = stmt.limit(limit)
    return list(self.db.scalars(stmt))
```

FastAPI router:

```python
    after_id: int | None = Query(default=None, ge=0),
    limit: int | None = Query(default=None, ge=1, le=100),
    ...
    return TodoService(db).list_todos(
        done=done, priority=priority, q=q, after_id=after_id, limit=limit
    )
```

Flask blueprint:

```python
    after_id = request.args.get("after_id", type=int)
    limit = request.args.get("limit", type=int)
    if limit is not None and not (1 <= limit <= 100):
        abort(422, description="limit must be in 1..100")
    todos = TodoService.list_todos(
        done=done, priority=priority, q=q, after_id=after_id, limit=limit
    )
```

The client pages on with the `id` of the last entry:
`?q=milk&limit=20` → `?q=milk&limit=20&after_id=<last id>` … until the page is empty.
Without `limit`, the old behaviour stays (all todos). `02-examples/pagination/` shows the cursor
variant with `(created_at, id)`.
