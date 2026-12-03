---
layout: cover
title: "Ch04 — Practical REST API development"
controls: false
fonts:
  sans: Lato
  mono: JetBrains Mono
  weights: '300,400,700,900'
---

# Practical REST API development

**Modern Python APIs — Day 1, Chapter 4**

---

# Today

1. Project setup in **Flask** and **FastAPI** — walkthrough, then **you**: start the starter and read it
2. **Routes, path and query parameters**, CRUD semantics
3. **Live:** one endpoint (`GET /todos/{id}`), me in Flask, **you** in FastAPI
4. **Database integration** with SQLAlchemy 2.0 — sessions, model, time zones
5. **Exercise:** search filter and bulk update, `pytest` tells you when you're done

*Annex: Tortoise ORM, external APIs, pagination, response shapes*

---

# The goal — a Todo API

```
POST   /todos              create
GET    /todos              list (with filter)
GET    /todos/{id}         retrieve
PATCH  /todos/{id}         partial update
DELETE /todos/{id}         delete
```

**Fields:**
```
id        int
title     str (required, 1..120)
done      bool (default false)
priority  int  (default 3, 1..5)
due_at    datetime | null
```

---

# Request flow — from HTTP to the database

```mermaid
flowchart LR
    C[Client] -->|POST /todos| R[Router<br/>Blueprint]
    R -->|TodoIn.<br/>model_validate| V{Valid?}
    V -->|no| E422[422<br/>Unprocessable]
    V -->|yes| S[TodoService<br/>.create]
    S --> M[Todo model]
    M --> DB[(SQLite)]
    DB --> M
    M -->|.to_dict / TodoOut| R
    R -->|201 Created| C
```

> The same flow in Flask and FastAPI. What differs: **how** validation happens (manual vs. automatic) and **who** holds the session (blueprint vs. dependency).

---

# Flask setup — layout

```
flask_todos/
├── app/
│   ├── __init__.py       # create_app()
│   ├── extensions.py     # db = SQLAlchemy(model_class=Base)
│   ├── models.py         # SQLAlchemy models
│   ├── schemas.py        # Pydantic IO schemas
│   ├── services.py       # business logic
│   └── blueprints/
│       └── todos.py      # blueprint with routes
└── wsgi.py               # gunicorn entry point
```

**Pattern:** *Application Factory* + *Blueprints*.

---

# Flask — application factory (1/2)

```python {2-3|9-13|15-16}
# app/__init__.py
from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

from .extensions import db
from .blueprints.todos import bp as todos_bp

def create_app(config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///todos.db"
    if config:
        app.config.update(config)

    db.init_app(app)
    app.register_blueprint(todos_bp, url_prefix="/todos")

    ...  # error handler and tables: next slide

    return app
```

---

# Flask — application factory (2/2)

```python {4-7|9-10}
def create_app(config: dict | None = None) -> Flask:
    ...  # config, db, blueprint: previous slide

    # Errors as JSON instead of HTML: Flask doesn't give you this for free
    @app.errorhandler(HTTPException)
    def handle_http_exception(e: HTTPException):
        return jsonify({"detail": e.description}), e.code

    with app.app_context():
        db.create_all()

    return app
```

---

# Flask — blueprint (1/2)

```python
# app/blueprints/todos.py
from flask import Blueprint, jsonify, request
from pydantic import ValidationError

from ..schemas import TodoIn
from ..services import TodoService

bp = Blueprint("todos", __name__)

@bp.post("")
def create_todo():
    try:
        payload = TodoIn.model_validate(request.get_json(silent=True) or {})
    except ValidationError as e:
        return jsonify({"detail": e.errors()}), 422
    todo = TodoService.create(payload)
    return jsonify(todo.to_dict()), 201
```

---

# Flask — blueprint (2/2)

```python
# app/blueprints/todos.py (continued)

@bp.get("")
def list_todos():
    done = request.args.get("done", type=lambda v: v.lower() == "true")
    priority = request.args.get("priority", type=int)
    todos = TodoService.list_todos(done=done, priority=priority)
    return jsonify([t.to_dict() for t in todos])
```

---
class: denser
---

# Flask — request hooks

Code that runs before or after **every** view:

```python
@app.before_request
def start_timer():
    g.start = time.perf_counter()                 # g = request-local storage
    g.request_id = request.headers.get("X-Request-ID") or uuid4().hex[:12]

@app.after_request
def add_headers(response):
    ms = (time.perf_counter() - g.start) * 1000
    response.headers["X-Request-ID"] = g.request_id
    response.headers["X-Response-Time"] = f"{ms:.1f}ms"
    return response                               # mandatory!
```

| Flask | FastAPI |
|---|---|
| `before_request` / `after_request` | `@app.middleware("http")` |
| `teardown_request` (also on exceptions) | `try/finally` in the middleware |
| `g` | `request.state` |

---

# FastAPI setup — layout

```
fastapi_todos/
└── app/
    ├── __init__.py
    ├── main.py           # create_app()
    ├── db.py             # engine, SessionLocal, Base
    ├── models.py         # SQLAlchemy models
    ├── schemas.py        # Pydantic IO schemas
    ├── routers/
    │   └── todos.py
    └── services/
        └── todo_service.py
```

**Pattern:** same idea as Flask, but `APIRouter` instead of `Blueprint`, and the session via `Depends` instead of the app context.

---

# FastAPI — `create_app()`

```python
# app/main.py
from fastapi import FastAPI
from .db import Base, engine
from .routers import todos

def create_app() -> FastAPI:
    app = FastAPI(title="Todos API", version="1.0.0")
    Base.metadata.create_all(bind=engine)     # demo only — use Alembic in prod
    app.include_router(todos.router, prefix="/todos", tags=["todos"])
    return app

app = create_app()
```

---
class: dense
---

# FastAPI — `APIRouter`

```python {2-7|9|12-14|17-21}
# app/routers/todos.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..schemas import TodoIn, TodoOut, TodoPatch
from ..services.todo_service import TodoService

router = APIRouter()

@router.post("", response_model=TodoOut, status_code=201)
def create_todo(payload: TodoIn, db: Session = Depends(get_db)):
    return TodoService(db).create(payload)

@router.get("", response_model=list[TodoOut])
def list_todos(done: bool | None = None,
               priority: int | None = None,
               db: Session = Depends(get_db)):
    return TodoService(db).list_todos(done=done, priority=priority)
```

---

# Your turn — start the starter and read it

The **starter** is a copy of this app with three pieces missing (`# TODO Task N`):

```bash
cd 4-practical-development-REST/03-exercises/starter/fastapi_todos
uvicorn app.main:app --reload --port 5331
```

Open <http://127.0.0.1:5331/docs> and `app/routers/todos.py`. **Task 1:** follow `?priority=3`:

- Where is the value **validated** (1–5)? Where does it end up in the **query**?
- In the Flask starter (`starter/flask_todos/app/blueprints/todos.py`): what does the same look like there?

<div class="badge badge-do">✍️ Your turn · 5 min</div>

---
layout: two-cols-header
---

# Path parameters

::left::

## Flask

```python
@bp.get("/<int:todo_id>")
def get_todo(todo_id: int):
    ...
```

- URL converters: `int`, `float`, `string`, `uuid`, `path`
- No converter → string by default
- No automatic OpenAPI mapping

::right::

## FastAPI

```python
@router.get("/{todo_id}")
async def get_todo(todo_id: int):
    ...
```

- **Type hints** drive parsing **and** validation
- `int`, `UUID`, `datetime`, Pydantic enums
- Constraints via `Path(ge=1, le=1000)`

---
layout: two-cols-header
class: denser
---

# Query parameters

::left::

## Flask

```python
done = request.args.get(
    "done",
    type=lambda v: v.lower() == "true",
)
limit = request.args.get(
    "limit", type=int, default=20,
)
```

> ⚠️ **Trap:** `type=bool` doesn't work: `bool("false") is True`, because every non-empty string is truthy. Hence the lambda.

- Explicit in every handler, validation by hand
- The lambda silently swallows typos (`?done=1` → `False`). FastAPI on the right answers with **422**

::right::

## FastAPI — `Query(...)`

```python
from fastapi import Query

@router.get("/todos")
async def list_todos(
    done: bool | None = None,
    priority: int | None = Query(default=None, ge=1, le=5),
    limit: int = Query(default=20, le=100),
):
    ...
```

- Constraints inline with `Query(ge=, le=, …)`
- **422** automatically on constraint violations
- Docs in Swagger UI for free

---

# CRUD — semantics & status codes

| Action | Method | URL | Status |
|--------|---------|-----|--------|
| Create | POST | `/todos` | 201 Created |
| List | GET | `/todos` | 200 OK |
| Retrieve | GET | `/todos/{id}` | 200 OK |
| Partial update | PATCH | `/todos/{id}` | 200 OK |
| Full replace | PUT | `/todos/{id}` | 200 OK |
| Delete | DELETE | `/todos/{id}` | 204 No Content |

---

# PUT vs. PATCH — semantics

| | **PUT** | **PATCH** |
|---|---------|-----------|
| Semantics | Fully **replace** | Partially **modify** |
| Body | **All** fields | Only the ones to change |
| Missing fields | Deleted / reset to default | Stay unchanged |
| Idempotent | ✅ | ⚠️ (usually, not guaranteed) |

> In practice most APIs use **only PATCH**. PUT is rare because clients rarely know the whole state.

---
layout: two-cols-header
class: denser
---

# PUT vs. PATCH — in practice

::left::

**PUT example** (replace everything):

```http
PUT /todos/42
Content-Type: application/json

{ "title": "New", "done": false,
  "priority": 3, "due_at": null }
```

→ If `priority` is missing from the body, it is reset to the default.

**PATCH example** (change only the title):

```http
PATCH /todos/42
Content-Type: application/json

{ "title": "Only the title changed" }
```

→ All other fields (`done`, `priority`, `due_at`) stay unchanged.

::right::

**When PUT still makes sense:**

- The client has just fetched the resource with `GET` → knows the full state
- **Optimistic concurrency** via `ETag` / `If-Match` header
- Admin tools / configuration APIs, where the full state is the source of truth

---
class: denser
---

# CRUD — Flask live

I type **one** endpoint, `GET /todos/<id>` with 404. In a moment you type it in FastAPI.

```python
# type this live
@bp.get("/<int:todo_id>")
def get_todo(todo_id: int):
    todo = db.session.get(Todo, todo_id)   # SQLAlchemy 2.0 — not Todo.query.get()
    if todo is None:
        abort(404, description=f"Todo {todo_id} not found")
    return jsonify(todo.to_dict())

# just show this (the example has 404 and 422 handling)
@bp.patch("/<int:todo_id>")
def patch_todo(todo_id: int):
    payload = TodoPatch.model_validate(request.get_json(silent=True) or {})
    todo = TodoService.patch(todo_id, payload)
    return jsonify(todo.to_dict())

@bp.delete("/<int:todo_id>")
def delete_todo(todo_id: int):
    TodoService.delete(todo_id)
    return "", 204
```

---

# Your turn — the same endpoint in FastAPI

In the FastAPI starter at `# TODO Task 2`: `GET /todos/{todo_id}`, unknown ID → 404.
Template: `patch_todo` right below. Done when `python -m pytest -k get` is green.

<v-click>

```python
# resolution
@router.get("/{todo_id}", response_model=TodoOut)
def get_todo(todo_id: int, db: Session = Depends(get_db)):
    try:
        return TodoService(db).get(todo_id)
    except TodoNotFound as e:          # the service raises instead of returning None
        raise HTTPException(404, str(e)) from e

# just show this (the example also uses try/except → 404)
@router.patch("/{todo_id}", response_model=TodoOut)
def patch_todo(todo_id: int, payload: TodoPatch, db: Session = Depends(get_db)):
    return TodoService(db).patch(todo_id, payload)
```

</v-click>

<div class="badge badge-do">✍️ Your turn · 7 min</div>

---

# DB session in Flask

**Pattern:** app-context-scoped session (`db.session`).

```python
# app/extensions.py
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase): ...

db = SQLAlchemy(model_class=Base)
```

```python
# Usage in the service
todo = Todo(title=payload.title, priority=payload.priority)
db.session.add(todo)
db.session.commit()
```

- `db.session` is a **scoped session per app context** (= a separate one per request)
- **You commit/roll back explicitly**: Flask-SQLAlchemy only cleans up the session on teardown

---
class: denser
---

# DB session in FastAPI

**Pattern:** a dependency with `yield`.

```python {5-6|9|12-13|14-17}
# app/db.py
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

engine = create_engine("sqlite:///todos.db")
SessionLocal = sessionmaker(bind=engine, autoflush=False)

class Base(DeclarativeBase): ...

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

→ Every request gets its **own session**, closed automatically.

---
class: denser
---

# SQLAlchemy 2.0 model

```python {3|11-12|13-16}
from datetime import datetime
from sqlalchemy import Boolean, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base
# UTCDateTime + _utcnow: next slide

class Todo(Base):
    __tablename__ = "todos"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(120))
    done: Mapped[bool] = mapped_column(Boolean, default=False)
    priority: Mapped[int] = mapped_column(Integer, default=3)
    due_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=_utcnow)
```

- **Type hints** as first-class citizens
- No more `Column(...)`: `mapped_column`
- Native `datetime | None` instead of `Optional[datetime]`
- **SQLite does not store a time zone**: `DateTime(timezone=True)` alone isn't enough, hence `UTCDateTime`
- **Flask is identical:** `db = SQLAlchemy(model_class=Base)` → `class Todo(db.Model)` in the same style

---

# Time zones — UTC in, UTC out

**SQLite does not store a time zone:** `+01:00` goes in, a naive time comes out.

```python
# models.py — writes UTC, reads tz-aware UTC
class UTCDateTime(TypeDecorator):
    impl = DateTime(timezone=True)
    cache_ok = True
    def process_bind_param(self, value, dialect):
        return value.astimezone(timezone.utc) if value else value
    def process_result_value(self, value, dialect):  # SQLite returns naive
        return value.replace(tzinfo=timezone.utc) if value else value
```

```python
# schemas.py — no time zone → 422, otherwise convert to UTC
due_at: AwareDatetime | None = None

@field_validator("due_at")
@classmethod
def due_at_to_utc(cls, v):
    return v.astimezone(timezone.utc) if v else v
```

---

# Choosing an ORM

| Situation | Choice |
|-----------|------|
| Established SQL stack, Flask or FastAPI | **SQLAlchemy 2.0** |
| Greenfield FastAPI, love of Pydantic | **SQLModel** (by the FastAPI author) |
| Greenfield FastAPI, Django team | **Tortoise ORM** |
| Document DB (Mongo) | **Beanie** |
| Purely async, small | **databases** + raw SQL |

---

# Key takeaways

- Structure with the **factory pattern** and **modular routers/blueprints**
- Define **path** and **query params** idiomatically
- **FastAPI** gives you validation and OpenAPI for free
- The **service** raises domain errors (`TodoNotFound`), the **router** translates them into HTTP (404)
- **SQLAlchemy 2.0** as the default ORM for both frameworks
- **Timestamps in UTC**: SQLite does not store a time zone

---

# Exercise — 25 minutes

`03-exercises/ch04_exercise.md` (with tips to expand), carrying on in the FastAPI starter:

3. **Title search:** `GET /todos?q=<substring>`, case-insensitive (`.icontains()`), combinable with `done`
4. **Bulk update:** `POST /todos/bulk-done` with `{"ids": [...]}` → `{"updated": n}`

Done when `python -m pytest` is green in the starter.

**Stretch goals:** the same tasks in the **Flask** starter · `smoke.sh` with real assertions · **keyset pagination** via `?after_id=N&limit=M`

Sample solution: `04-solutions/ch04_solution/` (both apps, tests, `smoke.sh`).

---

# What do you want to dig into tomorrow?

Tomorrow there is time for **two** deep dives. You have two votes (show of hands):

| # | Topic | Chapter |
|---|---|---|
| 1 | Accepting file uploads safely (whitelist, magic bytes, 413) | 5 |
| 2 | Configuration with `pydantic-settings` and `.env` | 6 |
| 3 | `parametrize` and fixture scopes: faster, shorter tests | 6 |
| 4 | DB connection pool and PgBouncer under load | 7 |
| 5 | Distributed tracing with OpenTelemetry | 8 |
| 6 | API versioning and deprecation/sunset headers | 8 |
| 7 | Rate limiting in production (slowapi + Redis) | 8 |
| 8 | Database migrations with Alembic | 8 |

---
layout: section
---

# 🎁 Annex — Bonus topics

*Only look at these if there is time left at the end of the core block — or as
self-study after the course.*

---

# Annex — Contents

| # | Topic | Slides |
|---|-------|--------|
| A1 | Tortoise ORM (async) | 1 |
| A2 | Integrating external APIs + tips | 2 |
| A3 | Pagination — offset vs. keyset, measured (`02-examples/pagination/`) | 3 |
| A4 | Response shapes — envelope vs. Link header | 1 |

> Each section is self-contained, so you can pick out individual ones.

---

# A1 · Tortoise ORM (FastAPI, async)

```python
from tortoise import Model, fields

class Todo(Model):
    id = fields.IntField(pk=True)
    title = fields.CharField(max_length=120)
    done = fields.BooleanField(default=False)
    priority = fields.IntField(default=3)
    due_at = fields.DatetimeField(null=True)
    created_at = fields.DatetimeField(auto_now_add=True)
```

- **Django-like**: everything goes through `Model`
- **Native async**
- Migrations: **aerich**
- Only makes sense for ASGI frameworks

---
layout: two-cols-header
class: denser
---

# A2 · Integrating external APIs

::left::

## Sync (Flask) — `requests`

```python
import requests

@bp.get("/<int:todo_id>/weather")
def weather(todo_id: int):
    db.get_or_404(Todo, todo_id)   # else 404
    r = requests.get(
        "https://wttr.in/Zuerich?format=%t",  # fixed city
        timeout=5,
    )
    return jsonify({"temp": r.text})
```

- Every worker blocks **until** the external service responds
- Scales via more worker processes

::right::

## FastAPI — `httpx`

```python
import httpx

@router.get("/{todo_id}/weather")
def weather(todo_id: int, db: Session = Depends(get_db)):
    try:
        TodoService(db).get(todo_id)
    except TodoNotFound as e:
        raise HTTPException(404, str(e)) from e
    with httpx.Client(timeout=5) as c:
        r = c.get("https://wttr.in/Zuerich?format=%t")
    return {"temp": r.text}
```

- `def`, because the service and session are synchronous → thread pool (chapter 3)
- `async def` + `httpx.AsyncClient` only with an async DB (`AsyncSession`)
- Client as a context manager → pool closed cleanly

---

# A2 · Integration — tips

- **Timeouts**: always set them (`timeout=5`)
- **Retries** with backoff (`tenacity`, `httpx` transport)
- **Circuit breaker** when the downstream is unstable (`pybreaker`)
- **Fallbacks**: think about what happens on failure
- **Logging** of the downstream call's latency

> Every external call is a potential **production incident**.

---

# A3 · Pagination — two approaches

**Limit/offset** (simple, slow for deep pages)

```
GET /todos?limit=20&offset=100
→ returns 20 rows starting at position 100
```

**Keyset** (recommended for large tables)

```
GET /todos?after_id=1234&limit=20
→ returns rows with id > 1234, ordered by id, limit 20
```

> **Core idea:** offset counts rows from the start (expensive), keyset jumps to a known position (cheap).

Demo: `02-examples/pagination/`, both approaches, and `python measure.py` measures them.

---

# A3 · Pagination — comparison

| | **Offset** | **Keyset** |
|---|------------|------------|
| Deep paging (page 1,000) | slow (O(N)) | fast (O(log N)) |
| Consistent on inserts | no — rows shift | yes — IDs are stable |
| Changing sort direction | free | needs different cursor logic |
| "Jump to page N" | trivial | not possible (next/prev only) |
| Code complexity | very low | moderate |

**Rules of thumb:**

- **< 1,000 rows** or an admin UI with "page N" → offset is fine
- **> 10k rows** or infinite scroll → **keyset** with a cursor (base64 key like `eyJpZCI6MTIzNH0=`, the ID stays internal)
- **Feeds, news feeds, mobile lists** → always keyset (consistency)

---

# A3 · Pagination — measured

<img src="/img/pagination_depth.png" class="mx-auto" style="max-height: 400px" alt="Offset rises linearly with depth, keyset stays flat">

---

# A4 · Response shapes

**List response as an envelope:**
```json
{
  "data": [
    {"id": 1, "title": "A"},
    {"id": 2, "title": "B"}
  ],
  "meta": {"total": 87, "next_cursor": "eyJpZCI6Mn0="}
}
```

- Pro: room for meta info (pagination, total)
- Con: one more level of nesting

**Alternative — bare array + Link header:**
```
HTTP/1.1 200 OK
Link: </todos?after_id=2>; rel="next"
```

---
layout: end
---

# End of day 1

## Tomorrow: validation, docs, tests, benchmarks, production

> _"Today the foundations. Tomorrow we make it production-ready."_
