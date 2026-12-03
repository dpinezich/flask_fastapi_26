---
layout: cover
title: "Ch01 — Overview & Comparison"
controls: false
fonts:
  sans: Lato
  mono: JetBrains Mono
  weights: '300,400,700,900'
---

# Flask vs. FastAPI
## Overview & comparison

**Modern Python APIs — Day 1, Chapter 1**

---

# Welcome

- **2 days**, **8 chapters**, **90 minutes** each
- Small example domains: **notes**, **todos**, **orders**: the same patterns, a different example each time
- Theory **+** live coding **+** exercises
- Slides, examples, exercises and sample solutions per chapter in the course folder

> **By the end of the course:** you can **justify** framework decisions and build a production-ready API yourself.

---

# How you work in this course

**Right now**, in the course folder with the venv active:

```bash
python 0-material/check_setup.py     # all ok? Then your setup is fine
```

Then start both starter apps, each in its own terminal:

```bash
cd 0-material/starter/hello_flask && python app.py                # port 5001
cd 0-material/starter/hello_fastapi && uvicorn app:app --port 8000
```

Open <http://127.0.0.1:8000/docs>. If you see Swagger UI, you are ready. Then stop both with `Ctrl+C`.

- Every exercise lives in `03-exercises/`, often with a `starter/` and a `pytest` self-check: green = done
- If you get stuck: raise your hand. We fix it on the side or in the break, not in front of the group

<div class="badge badge-do">✍️ Your turn · 7 min</div>

---

# Course roadmap

| Day | Chapter | Topic |
|-----|---------|-------|
| 1 | 1 | **Overview & Comparison** ← *we are here* |
| 1 | 2 | Architecture of scalable APIs |
| 1 | 3 | Async & Performance |
| 1 | 4 | CRUD APIs in practice |
| 2 | 5 | Validation, Pydantic, Swagger |
| 2 | 6 | Tests & Extensibility |
| 2 | 7 | Benchmarking & Scaling |
| 2 | 8 | Production Best Practices |

---

# The thread through the course: the notes API

| Chapter | What happens to the notes API |
|---|---|
| 1 | today: `/healthz` in the exercise, a preview of the health checks in chapter 7 |
| 2 | **split into layers:** router, service, repository |
| 6 | **test it:** fake repository, `dependency_overrides` |
| 7 | **measure it under load:** p95, workers, liveness and readiness |
| 8 | **make it production-ready:** logging, metrics, JWT, settings |

In between, separate examples: async (chapter 3), todos with a database (chapter 4), users and bookings for validation (chapter 5).

> The exercises in chapters 6–8 each come with a starter or the sample solution. You don't need to finish every exercise to keep up.

<div class="badge badge-thread">🧵 Notes API</div>

---

# Today in 90 minutes

1. History & goals of both frameworks
2. **Live demo:** Hello API in both, then **task 1**
3. Synchronous vs. asynchronous
4. Routing, middleware, dependency injection, then **task 2**
5. Community & ecosystem
6. Decision framework *"Which framework when?"*, **task 3** as a group

---

# Flask — 2010

## Armin Ronacher · Pocoo/Pallets projects

- Started in 2010 as an **April Fools' joke** (the "Denied!" framework); the joke went down so well that it turned into a real project
- **WSGI** (Web Server Gateway Interface): synchronous
- Minimal core, everything else via extensions
- Philosophy: *explicit is better than implicit*, "unopinionated"

```python
from flask import Flask
app = Flask(__name__)

@app.route("/")
def hello():
    return "Hello, Flask!"
```

---

# FastAPI — 2018

## Sebastián Ramírez (tiangolo)

- Built on **Starlette** (ASGI) + **Pydantic**
- **Type hints** as a first-class feature
- Auto-generated **OpenAPI** + **Swagger UI** + **ReDoc**
- Async-first, sync-compatible

```python
from fastapi import FastAPI
app = FastAPI()

@app.get("/")
async def hello() -> dict[str, str]:
    return {"message": "Hello, FastAPI!"}
```

---

# Side by side — philosophy

| | **Flask** | **FastAPI**            |
|---|-----------|------------------------|
| First release | 2010 | 2018                   |
| Protocol | WSGI (sync) | ASGI (async)           |
| Types | optional | **important**          |
| OpenAPI | via extension | **built in**           |
| Philosophy | micro, "unopinionated" | opinionated, modern    |
| Community | mature, broad | young, growing fast    |

→ *We look at what **WSGI** vs. **ASGI** means in detail in **chapter 3**.*

---

# Live demo: you type along

In the terminal, from the course folder (course venv active, starter apps stopped):

```bash
# Terminal 1
cd 1-overview-and-comparison/02-examples/hello_flask
flask --app app run --port 5001

# Terminal 2
cd 1-overview-and-comparison/02-examples/hello_fastapi
uvicorn app:app --reload --port 5002
```

Then:
```bash
curl 127.0.0.1:5001/hello
curl 127.0.0.1:5002/hello
curl 127.0.0.1:5002/items/42      # typed path parameter
curl 127.0.0.1:5002/items/abc     # ← 422: FastAPI validates the type
open http://127.0.0.1:5002/docs   # ← Swagger UI
```

<div class="badge badge-do">✍️ Your turn · 7 min</div>

---

# What you just saw

- **Both frameworks** return the same JSON response
- FastAPI generates `/docs` and `/redoc` automatically
- FastAPI validates types (`/items/abc` → **422** with a JSON error body), Flask doesn't
- The amount of code is **comparable**

> **Takeaway:** the differences rarely lie in lines of code, but in *the features you get for free*.

---

# Your turn: task 1

`03-exercises/ch01_exercise.md`, task 1. You work in `03-exercises/starter/`; the demo stays unchanged.

- Both starter apps get **`GET /healthz`** → `{"status": "ok"}`, status code `200`
- The place is marked with `# TODO task 1` in the code

```bash
cd 1-overview-and-comparison/03-exercises/starter
pytest -k healthz       # green = done
```

The two `version` tests stay red; they come in task 2.

<div class="badge badge-do">✍️ Your turn · 6 min</div>

---

# Sync vs. async — the fundamental question

**Synchronous (Flask, default):**
A request blocks a worker **until it finishes**.

**Asynchronous (FastAPI, default):**
A worker can hold **many** requests at the same time.
While it waits for I/O, it works on others.

> **Rule of thumb:** async pays off **when there is a lot of waiting on I/O** (databases, external APIs).
> CPU-bound code does **not** get faster with `async`.

---

# The restaurant analogy

**Sync vs. async:**

**Sync waiter:** brings one table its food, waits in the kitchen, then goes to the next table. **One task after another.**

**Async waiter:** takes orders from several tables. **Only has to wait when no food is ready.** Brings food out as soon as it's ready.

> **Guess first:** three requests, each waiting 100 ms for the database, one worker. How long does it take sync, how long async?

<div class="badge badge-predict">🤔 Predict</div>

---

# The restaurant analogy

```mermaid
gantt
    title Three requests · one worker · 100 ms DB wait each
    dateFormat X
    axisFormat %s ms

    section Sync (Flask default)
    Req A blocks worker    :done, 0, 100
    Req B blocks worker    :done, 100, 200
    Req C blocks worker    :done, 200, 300

    section Async (FastAPI default)
    Req A waits            :active, 0, 100
    Req B waits            :active, 0, 100
    Req C waits            :active, 0, 100
```

> **Sync:** 300 ms total, the time adds up.
> 
> 
> **Async:** 100 ms total, the DB wait time overlaps.
> Same code, same DB, same worker; only the waiting happens in parallel.

---

# Routing — Flask

## Decorator + URL converters

```python
@app.route("/items/<int:item_id>")
def read_item(item_id: int):
    return {"id": item_id}

@app.route("/items", methods=["POST"])
def create_item():
    data = request.get_json()
    return data, 201
```

- URL parameters via `<converter:name>`
- No parsing based on type hints
- No automatic response schema

---

# Routing — FastAPI

## Types drive the parsing

```python {1-3|5-7}
@app.get("/items/{item_id}")
async def read_item(item_id: int) -> dict:
    return {"id": item_id}

@app.post("/items", status_code=201)
async def create_item(item: Item) -> Item:
    return item
```

- URL and query parameters are **typed**
- Request body via a **Pydantic model**
- Validation and OpenAPI happen **automatically**

---
layout: two-cols-header
---

# Middleware

::left::

## Flask — request hooks

```python
@app.before_request
def log_request():
    app.logger.info("→ %s %s",
                    request.method,
                    request.path)

@app.after_request
def add_header(response):
    response.headers["X-App"] = "flask-demo"
    return response
```

- Separate before/after hooks
- `async def` possible (Flask ≥ 2.0), but **no** concurrency gain on WSGI
- Runs in the request context (`g`, `request`)

::right::

## FastAPI — ASGI

```python
@app.middleware("http")
async def add_header(request, call_next):
    response = await call_next(request)
    response.headers["X-App"] = "fastapi-demo"
    return response
```

- One `async` stack, `call_next` = pipeline
- ASGI standard → all Starlette middlewares
- `app.add_middleware(CORSMiddleware, …)`

---
layout: two-cols-header
---

# Dependency injection

::left::

## Flask — no built-in DI

```python
def get_db():
    if "db" not in g:
        g.db = connect()
    return g.db

@app.route("/users/<int:user_id>")
def get_user(user_id: int):
    db = get_db()
    user = db.get(User, user_id)
    return {"id": user.id, "name": user.name}
```

- Helper + global `g` object
- Call it manually in every handler
- Lifecycle via `teardown_appcontext`

::right::

## FastAPI — `Depends()`

```python
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/users/{user_id}")
def get_user(user_id: int,
             db: Session = Depends(get_db)):
    return db.get(User, user_id)
```

- First-class in the signature
- `yield` = setup + automatic teardown
- Recursive: dependencies of dependencies

---
layout: two-cols-header
---

# Dependency injection — in practice

::left::

## Flask — tests

```python
# In tests: replace get_db with a monkey-patch
def test_user(app, monkeypatch):
    # FakeDB = in-memory dummy
    monkeypatch.setattr("myapp.views.get_db",
                        lambda: FakeDB())
    resp = app.test_client().get("/users/1")
```

- Monkey-patching required
- `g` is thread-local → somewhat fragile
- More boilerplate per test fixture

::right::

## FastAPI — tests

```python
# In tests: override registered once
client = TestClient(app)
app.dependency_overrides[get_db] = FakeDB
resp = client.get("/users/1")
```

- `dependency_overrides`: targeted and clean
- Applies to **all** routes that use `Depends(get_db)`
- After the test: `app.dependency_overrides = {}`

> **Day 2, chapter 6** goes deep into the testing mechanics.

---

# Your turn: task 2

`03-exercises/ch01_exercise.md`, task 2, again in `03-exercises/starter/`:

- Constants **`APP_NAME`** and **`APP_VERSION`** at the top of the file (`# TODO task 2`)
- **`GET /version`** → `{"app": "hello-flask", "version": "0.1.0"}` or `"hello-fastapi"`
- The values come from the constants, not as literal text in the response

```bash
pytest                  # all 4 tests green = done
```

**Stretch goal:** measure the response time of both apps with `curl -w "%{time_total}\n"`.

<div class="badge badge-do">✍️ Your turn · 8 min</div>

---

# Ecosystem — Flask

## Mature, broad, proven

- **Flask-SQLAlchemy**: ORM integration
- **Flask-Migrate**: Alembic migrations wrapper
- **Flask-Login / Flask-Security**: auth
- **flask-smorest**: structured REST + OpenAPI *(recommended, we use it in the course)*
- **Flask-RESTful**: *(legacy, barely maintained, avoid for new projects)*
- **Flask-Limiter**: rate limiting
- **Jinja2** built in: server-side rendering

> Strong for classic web apps with HTML rendering.

---

# Ecosystem — FastAPI

## Young, but grown rapidly

- **Pydantic v2**: validation & serialisation (inherent to FastAPI)
- **SQLModel** (Ramírez): ORM + Pydantic models combined
- **Tortoise-ORM / Beanie**: async ORMs (Postgres, MongoDB)
- **SlowAPI**: rate limiting
- **PyJWT / bcrypt**: JWT tokens + password hashing

> No first-class templating story. The focus is **API only**.

---

# GitHub stars as an indicator

| Framework | Stars (as of July 2026) | Trend |
|-----------|--------------------------|-------|
| Flask | ~72k | stable |
| FastAPI | ~100k | growing strongly, has overtaken Django |
| Django | ~88k | stable (different territory) |

> Stars ≠ quality. But **growth momentum** reflects where new projects are being started.

Source: github.com/pallets/flask · github.com/fastapi/fastapi · github.com/django/django (can be checked live)

---

# Which framework when?

| Requirement | Flask | FastAPI |
|-------------|:-----:|:-------:|
| Server-rendered web app | ✅ | ❌ |
| Extending a legacy Flask project | ✅ | ⚠️ |
| New REST/JSON API | ⚠️ | ✅ |
| High concurrency / I/O load | ❌ | ✅ |
| Auto documentation out of the box | ❌ | ✅ |
| Team with Python beginners | ✅ | ⚠️ |
| Strong type discipline wanted | ⚠️ | ✅ |
| Integrating data-heavy ML/data pipelines | ✅ | ✅ |

---

# Decision heuristic

| Situation | Recommendation |
|---|---|
| Extending an existing app | **Stay with the current framework** |
| New API · team comfortable with types or willing to learn | **FastAPI** |
| New API · time pressure · no type hint experience | **Flask** |

> **No dogma:** if the team has worked with Flask for 8 years, Flask is often the most rational choice.

---

# Anti-patterns in the decision

- ❌ *"FastAPI is newer, so it's better"*: no reason for a rewrite
- ❌ *"Flask is legacy"*: Flask 3.x is actively maintained and still strong
- ❌ *"Async makes everything faster"*: only for I/O
- ❌ *"We need both"*: **one** framework per service

> **Decision criterion:** does the framework fit *this* problem of *this* team?

---

# Task 3: decision matrix as a group

Take one project from the group (or an invented one) through the matrix from `ch01_exercise.md`:

| Criterion | Weight (1–5) | Flask (1–5) | FastAPI (1–5) |
|-----------|:---:|:---:|:---:|
| New vs. existing | | | |
| Team experience | | | |
| Performance needs | | | |
| Importance of OpenAPI | | | |
| Templating/HTML needed | | | |
| Async I/O intensity | | | |

**Would you follow the recommendation?** If not: which criterion is missing from the matrix?

<div class="badge badge-do">✍️ Your turn · 7 min</div>

---

# Key takeaways

- Flask = **hand-built**: explicit, flexible, little magic
- FastAPI = **batteries included**: types, Pydantic, OpenAPI, async built in
- The async advantage applies **only** to I/O-heavy workloads
- The **decision** depends on team + project context, not "religion"
- Both are **actively maintained in 2026** and legitimate

---
layout: end
---

# Next up: Chapter 2

## Architecture of scalable APIs

> _"A router is not a service. A service is not a repository. Clean separation saves teams."_
