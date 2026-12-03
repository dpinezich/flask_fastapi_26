---
layout: cover
title: "Ch06 — Tests & Extensibility"
controls: false
fonts:
  sans: Lato
  mono: JetBrains Mono
  weights: '300,400,700,900'
---

# Testability & Extensibility

**Modern Python APIs — Day 2, Chapter 6**

---

# Today

1. **Tests = architecture**
2. Test pyramid
3. Flask test client
4. FastAPI test client
5. **Mocking** external dependencies
6. **Dependency override** as the killer feature
7. Anti-patterns (organisation and coverage in the annex)
8. Exercise: test an API end to end

Two **your turn** moments: your first test, overrides in action

---

# Key idea

> *"If your code is hard to test,*
> *your architecture is the problem, not the testing."*

**Tests force a clean separation:**

- Clear dependencies (no global state)
- Pure functions (input → output)
- Swappable components

---
layout: two-cols-header
---

# Test pyramid

::left::

```mermaid
flowchart TB
    E2E["E2E · 5%<br/>slow · fragile"]
    INT["Integration · 25%<br/>TestClient + DB"]
    UNIT["Unit · 70%<br/>pure logic · ms-fast"]
    E2E --> INT --> UNIT
    style E2E fill:#ffcdd2,stroke:#c62828
    style INT fill:#fff3e0,stroke:#f57c00
    style UNIT fill:#c8e6c9,stroke:#2e7d32
```

::right::

- **Unit**: services, domain logic without I/O
- **Integration**: with DB, with TestClient
- **E2E**: full environment, real browser/CLI

> **Rule of thumb:** Lots of cheap tests at the bottom, few expensive ones at the top. If you flip it ("test ice-cream cone"), you end up with a slow suite and unclear failure signals.

---

# Unit tests

**Goal:** check business rules in isolation.

```python
def test_create_rejects_empty_title():
    repo = FakeNoteRepository()
    svc = NoteService(repo)
    with pytest.raises(DomainError):
        svc.create(NoteIn(title="   ", body=""))
```

- **No** DB, **no** HTTP server
- Millisecond-fast
- Reason for failure: clear

> If the service accepts a **FakeNoteRepository**, testing is easy.

---
class: dense
---

# FakeRepository

```python {3-6|8-12|14-15}
from dataclasses import dataclass, field

@dataclass
class FakeNoteRepository:
    _store: dict[int, Note] = field(default_factory=dict)
    _next_id: int = 1

    def add(self, note: Note) -> Note:
        note.id = self._next_id
        self._store[self._next_id] = note
        self._next_id += 1
        return note

    def get(self, nid: int) -> Note | None:
        return self._store.get(nid)
```

- **Satisfies the Protocol** from `repositories.py`
- No external dependency
- You write it **once** and reuse it in many tests

---

# Integration tests

**Goal:** run through the real wiring: DB + router.

```python
@pytest.fixture
def client(tmp_path, monkeypatch):
    # SQLite file just for this test run; monkeypatch removes
    # the environment variable again automatically after the test
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/t.db")
    app = create_app()
    return TestClient(app)

def test_roundtrip(client):
    r = client.post("/notes", json={"title": "X"})
    assert r.status_code == 201
    nid = r.json()["id"]
    assert client.get(f"/notes/{nid}").status_code == 200
```

---

# Your turn: your first test

The exercise starter contains `tests/test_first_unit.py` with two gaps:

```bash
cd 6-focus-on-testability-and-extensibility/03-exercises/starter
python -m pytest            # 2 red → fill the gaps → 2 green
```

```python
found = ...                 # TODO: fetch the note by its ID
with pytest.raises(...):    # TODO: which exception for an unknown ID?
    service.get(42)
```

No `TestClient`, no HTTP: service + `InMemoryNoteRepository` are enough.

<div class="badge badge-do">✍️ Your turn · 4 min</div>

---
layout: two-cols-header
class: dense
---

# Flask test client

::left::

```python
import pytest
from app import create_app

@pytest.fixture
def client():
    app = create_app({
        "SQLALCHEMY_DATABASE_URI":
            "sqlite:///:memory:",
        "TESTING": True,
    })
    with app.test_client() as client:
        yield client

def test_create_note(client):
    r = client.post(
        "/notes",
        json={"title": "Hi"},
    )
    assert r.status_code == 201
    assert r.get_json()["title"] == "Hi"
```

::right::

- `app.test_client()` simulates requests **without an HTTP server**
- `client.post(url, json=dict)` handles the Content-Type for you
- `r.get_json()` parses JSON
- Test config (`TESTING=True`, in-memory SQLite) injected via `create_app({...})`

> **Advantage:** Fast, no network, no setup script. Hard to beat for smoke-testing endpoints.

---
layout: two-cols-header
---

# FastAPI test client

::left::

```python
from fastapi.testclient import TestClient
from app.main import app

# Short & without lifespan:
def test_create_note():
    client = TestClient(app)
    r = client.post(
        "/notes", json={"title": "Hi"},
    )
    assert r.status_code == 201

# With lifespan (startup/shutdown):
def test_with_lifespan():
    with TestClient(app) as client:
        r = client.get("/healthz")
        assert r.status_code == 200
```

::right::

- Built on **httpx**: API like `requests` / `httpx.Client`
- Supports **sync and async** endpoints transparently
- `TestClient(app)` is enough for stateless endpoints
- `with TestClient(app) as client:` activates lifespan / startup hooks

> **Rule of thumb:** Does the app have a `lifespan` or startup events? → always use it as a context manager. More on the next slide.

---
layout: two-cols-header
---

# TestClient — the lifespan pitfall

::left::

```python {1-3|5-7}
# Without with: lifespan does NOT run
client = TestClient(app)
client.get("/healthz")    # ← no DB engine

# With with: lifespan runs correctly
with TestClient(app) as client:
    client.get("/healthz")   # ✓ all set
```

::right::

**`with TestClient(app) as client:`** activates `lifespan`, or the **deprecated** `@app.on_event("startup")` in older code.

**When `with` is mandatory:**

- DB connection pools in `lifespan`
- Redis client in `lifespan`
- Warm-up caches, preloading
- Background tasks registered at startup

> **Rule of thumb:** Does the app have a `lifespan` (or still the deprecated `@on_event("startup")`)? → **always** use TestClient as a context manager.

---

# Dependency override — the idea

```python
# Production: DB connection from the real engine
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

In the test we want **the same endpoint**, but a **different DB**, without changing any code.

FastAPI provides `app.dependency_overrides` for exactly this:

```python
app.dependency_overrides[get_db] = override_get_db
```

> **Result:** Every endpoint that uses `Depends(get_db)` now gets `override_get_db()`.

---
layout: two-cols-header
class: denser
---

# Dependency override — full example

::left::

```python {2-10|12-17}
# --- Test setup ---
from sqlalchemy.pool import StaticPool
engine_test = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,  # 1 connection = 1 DB
)
# tables in exactly this one DB:
Base.metadata.create_all(engine_test)
SessionTest = sessionmaker(bind=engine_test)

def override_get_db():
    db = SessionTest()
    try:
        yield db
    finally:
        db.close()
```

::right::

```python
# --- pytest fixture ---
@pytest.fixture
def client():
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()   # important!
```

- Set it up **per test** and call `clear()` at the end, otherwise overrides leak between tests
- Works for **any** dependency (not just the DB): auth, settings, external clients
- More work in Flask, usually via app factory + config + pytest fixtures

---

# Your turn: overrides in action

```bash
cd 6-focus-on-testability-and-extensibility/02-examples/dep_override_demo
python -m pytest -v
```

Open `tests/conftest.py` and `tests/test_overrides.py` and find:

1. **What** gets replaced? (`get_email_sender`, `get_settings`)
2. **Where** is it removed again? (`dependency_overrides.clear()`)
3. Which test switches off a feature flag **without** a new fixture?

<div class="badge badge-do">✍️ Your turn · 3 min</div>

---

# Mocking — the philosophy

- **Mock what you don't own** (external HTTP, external DBs)
- **Fake/stub what you own** (repositories, services)
- **Don't mock everything**, or you end up testing the mock, not the code

```python
# ✓ Sensible: mock the external API
respx_mock.get("https://wttr.in").respond(200, text="15°C")

# ✗ Bad: mocking an internal service even though a fake is simpler
mocker.patch("app.services.NoteService.create", return_value=Note(...))
```

---
layout: two-cols-header
zoom: 0.95
---

# Mocking external HTTP calls

::left::

## FastAPI / httpx — `respx`

```python
import respx
from httpx import Response

@respx.mock
def test_weather(client):
    respx.get("https://wttr.in/zurich").mock(
        return_value=Response(200, text="15°C"))
    r = client.get("/weather?city=zurich")
    assert r.json()["temp"] == "15°C"
```

- Clean route matchers
- Assertable: `respx.calls.call_count == 1`
- Async **and** sync

::right::

## Flask / requests — `responses`

```python
import responses

@responses.activate
def test_weather(client):
    responses.add(responses.GET,
        "https://wttr.in/zurich",
        body="15°C", status=200)
    r = client.get("/weather?city=zurich")
    assert r.get_json()["temp"] == "15°C"
```

- `@responses.activate` turns on the mocking
- Predefined response on match
- The counterpart to respx for `requests`

---

# Anti-patterns

- ❌ Tests that check **hardcoded strings** against a foreign system ("string match in HTML")
- ❌ Global DB state between tests (order dependencies)
- ❌ Mocking what you wrote yourself: use a fake instead
- ❌ `time.sleep` in tests: make them deterministic
- ❌ One app instance across all tests: configuration isn't isolated

---

# Key takeaways

- **Tests enforce a clean architecture**
- **Pyramid:** many units, some integration, few E2E
- `app.test_client()` (Flask) and `TestClient(app)` (FastAPI)
- **Dependency override** is FastAPI's killer feature
- **Mock** external boundaries, **fake** internal services
- **Pydantic settings** for 12-factor config (annex)
- A **feature-based** folder structure scales (annex)

---

# Exercise — 20 minutes

See `03-exercises/ch06_exercise.md`, template in `03-exercises/starter/`:
Notes API with `NoteService`, `InMemoryNoteRepository` and a `client` fixture.

1. **Feature:** `NoteService.search()` + `GET /notes/search?q=…`
2. **Unit tests** for `search` with `InMemoryNoteRepository`, without `TestClient`
3. **Integration tests** via the `client` fixture (`TestClient`)
4. Mock the `/weather` call to `wttr.in` with **respx**

**Stretch goal:** replace the repository with a fake via `app.dependency_overrides[get_repo]`.

This is your notes API from chapter 2. Your own code works for tasks 1–3; tips are in the exercise file.

<div class="badge badge-do">✍️ Your turn · 20 min</div>
<div class="badge badge-thread">🧵 Notes API · step 2</div>

---
layout: section
---

# 🎁 Annex — Bonus topics

*Only look at these if there's time left at the end of the core block, or as
self-study after the course.*

---

# Annex — contents

| # | Topic | Slides |
|---|-------|--------|
| A1 | Monkey-patching time | 3 |
| A2 | Config management with pydantic-settings | 5 |
| A3 | Dependency injection in depth | 4 |
| A4 | Code organisation — blueprints & feature layout | 4 |
| A5 | Fixture scopes — performance vs. isolation | 4 |
| A6 | Parametrize — many cases, one test | 5 |
| A7 | Test organisation & coverage | 2 |
> Each section is self-contained, so you can pick out individual ones.

---

# A1 · Monkey-patching time

**Problem:** Tests that call `datetime.now()` are **not reproducible**:
"expired?", "older than 7 days?", "in the same month?" depend on when the test runs.

**Three solutions, from least to most clean:**

```python
# 1. freezegun: third-party package, one decorator
from freezegun import freeze_time

@freeze_time("2026-01-01 10:00:00")
def test_token_expired():
    token = create_token()  # iat = 2026-01-01 10:00
    with freeze_time("2026-01-01 10:16:00"):
        assert is_expired(token)  # 16 min later → True
```

---

# A1 · Monkey-patching time

**Problem:** Tests that call `datetime.now()` are **not reproducible**:
"expired?", "older than 7 days?", "in the same month?" depend on when the test runs.

```python
# 2. monkeypatch: built into pytest, no third-party package
def test_timestamp(monkeypatch):
    monkeypatch.setattr("app.services.now", lambda: datetime(2026, 1, 1, 10, 0))
```
---

# A1 · Monkey-patching time

**Problem:** Tests that call `datetime.now()` are **not reproducible**:
"expired?", "older than 7 days?", "in the same month?" depend on when the test runs.

```python
# 3. Clock injection: best practice, no patching needed
class OrderService:
    def __init__(self, repo, clock=lambda: datetime.now(timezone.utc)):
        self._now = clock        # test injects a fake clock (tz-aware!)
```

> **Rule:** The time is a **dependency, just like a DB**. If you inject it, you don't need patches, and your production code gets clearer along the way.

---
layout: two-cols-header
---

# A2 · Config management

::left::

```python
from pydantic_settings import (
    BaseSettings, SettingsConfigDict)

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="APP_",
        extra="ignore",
    )

    database_url: str = "sqlite:///./app.db"
    debug: bool = False
    jwt_secret: str  # required, no default
    redis_url: str | None = None

settings = Settings()
```

::right::

**Pydantic settings — what you gain:**

- Values come from **environment variables** or a `.env` file
- **Typed** and validated
- A required value is missing → the app doesn't start
- `env_prefix="APP_"` picks up only the app's own variables
- `extra="ignore"` tolerates unrelated environment variables

> **12-factor:** Identical code in dev/stage/prod, only the config changes.

---

# A2 · Config per environment

**Problem:** The local DB is SQLite, the test DB is in-memory, staging runs Postgres.
Three configs, the same code.

**Convention:**

```
.env.example → template with placeholders  (committed, the only one!)
.env.local   → local development           (in .gitignore)
.env.test    → unit/integration tests      (in .gitignore)
.env.staging → staging deployments         (in .gitignore)
.env.prod    → production                  (in .gitignore)
```

---

# A2 · Config per environment

**Selected via an environment variable at startup:**

```python
import os
env = os.getenv("APP_ENV", "local")
settings = Settings(_env_file=f".env.{env}")
```

> `_env_file=` at instantiation overrides **only** the env file;
> the rest of `model_config` (prefix, `extra`, …) stays intact.
> Replacing `Settings.model_config = …` afterwards would wipe out the
> **entire** config. Anti-pattern.

---

# A2 · Config per environment

**What you gain:**

- Tests run with their own `.env.test`, so no accidental production calls
- Easy onboarding: `cp .env.example .env.local` and off you go
- CI sets `APP_ENV=test` as an environment variable and automatically loads the right config

> **Principle:** The same codebase, different config. 12-factor app, [factor III](https://12factor.net/config).

---
layout: two-cols-header
class: dense
---

# A2 · Secrets & config hygiene

::left::

**Where do secrets go?**

- Never in `.env.prod` files in production
- Use a **secret store** instead: Vault · AWS SSM · GCP Secret Manager · K8s Secrets
- `SecretStr` in Pydantic masks values in `repr()` / logs

**Practical rules:**

- **Commit** `.env.example` (without values)
- `.env.*` in `.gitignore`, including `.env.local`
- **Fail fast at startup:** missing required variable → the app doesn't start
- **One** `Settings` object via `@lru_cache`, not a new one in every handler

::right::

```python
@lru_cache
def get_settings() -> Settings:
    return Settings()

@router.get("/config")
def config(s: Settings = Depends(get_settings)):
    return {"log_level": s.log_level}
```

> 👉 **Chapter 8** goes deeper: Vault/SSM integration, rotation, CORS origins via `BaseSettings`.

---

# A3 · Dependency injection

**What's it about?** Components receive their dependencies as **parameters** instead of creating them themselves.
The benefit only shows once you test.

**Bad — hard-wired:**
```python
class NotificationService:
    def __init__(self):
        self.smtp = SMTPClient("mail.example.com")   # ← can't test without a network
```

---

# A3 · Dependency injection

**Good — injected:**
```python
class NotificationService:
    def __init__(self, mailer: Mailer):              # ← accepts a Protocol
        self.mailer = mailer
```

→ In the test: `NotificationService(FakeMailer())` stores messages in a list instead of sending them.
→ In production: `NotificationService(SMTPMailer(settings.smtp_host))` sends real mail.

---

# A3 · Dependency injection

**Three consequences:**

- **Testability** comes for free: no mocks, no patches
- **Configurability** moves up (composition root)
- **Maintainability** improves: the class doesn't know *who* builds the mailer, only *that* it gets one

> **Rule of thumb:** If a class *calls* `import requests` / `import boto3` instead of taking it as a parameter, you can no longer test it in isolation.

---
layout: two-cols-header
class: denser
---

# A3 · Hierarchical FastAPI dependencies

::left::

```mermaid
flowchart TB
    R["@router.get<br/>get(id, svc)"] --> NS["get_notes_service"]
    NS --> DB["get_db<br/>(yields Session)"]
    DB --> ENG["get_engine"]
    ENG --> S["get_settings"]
    style R fill:#e3f2fd,stroke:#1976d2
    style S fill:#c8e6c9,stroke:#2e7d32
```

→ FastAPI resolves the graph **from the leaves**, which in the diagram is bottom to top: `get_settings` first, the route last.

::right::

```python {1-3|5-10|12-14|16-17|19-22}
@lru_cache                  # once per process
def get_settings() -> Settings:
    return Settings()

@lru_cache                  # 1 engine + pool per URL
def _engine_for(url: str) -> Engine:
    return create_engine(url)

def get_engine(s: Settings = Depends(get_settings)):
    return _engine_for(s.database_url)

def get_db(e: Engine = Depends(get_engine)):
    with Session(e) as db:
        yield db

def get_notes_service(db: Session = Depends(get_db)):
    return NoteService(SqlNoteRepository(db))

@router.get("/notes/{id}")
def get(id: int,
        svc: NoteService = Depends(get_notes_service)):
    return svc.get(id)
```

---

# A4 · Extensibility — blueprints & routers

**Why?** A `main.py` with all endpoints grows to 2,000+ lines. Modularisation
means: a new feature = a new file, without touching `main.py`.

**Flask — Blueprint:**
```python
from flask import Blueprint
users_bp = Blueprint("users", __name__, url_prefix="/users")

@users_bp.get("/<int:user_id>")
def get_user(user_id):
    ...
```

---

# A4 · Extensibility — blueprints & routers

**FastAPI — APIRouter:**
```python
from fastapi import APIRouter
users_router = APIRouter(prefix="/users", tags=["users"])

@users_router.get("/{user_id}")
def get_user(user_id: int):
    ...
```

**Plug them together in the composition root** (`app/__init__.py` or `app/main.py`):
```python
app.register_blueprint(users_bp)      # Flask
app.include_router(users_router)      # FastAPI
```

> **FastAPI bonus:** `tags=["users"]` groups the endpoints in Swagger UI, so the docs get *better* when you modularise, not worse.

---

# A4 · Feature-by-feature structure

**Two folder philosophies:**

| Layer-first (classic) | Feature-first (scales) |
|---|---|
| `routers/`, `models/`, `services/`, `schemas/` | `users/`, `todos/`, `orders/`, `core/` |
| New feature = 4 files in 4 folders | New feature = 1 folder with 4 files |
| With 20 features: every folder is cluttered | With 20 features: the top level stays clear |
| `git log` shows cross-cutting changes | `git log` shows feature history |

---

# A4 · Feature-by-feature structure

**Two folder philosophies:**

```
app/
├── users/
│   ├── models.py    schemas.py    service.py    router.py
├── todos/
│   ├── models.py    schemas.py    service.py    router.py
├── core/
│   ├── config.py    db.py
└── main.py          # only: include_router(users_router); include_router(todos_router)
```

> **Rule of thumb:** From about 5 features on, feature-first pays off. Before that it's over-structured.

---

# A5 · Fixture scopes — performance vs. isolation

**Problem:** A test suite with 500 tests takes 4 minutes, much of it repeated setup
(DB engine, schema, auth token). Fixture scopes solve this, but with a trade-off.

```python
@pytest.fixture(scope="session")     # once for the whole test session
def engine():
    return create_engine("sqlite:///:memory:")

@pytest.fixture(scope="module")      # once per test module (file)
def schema(engine):
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)

@pytest.fixture(scope="function")    # default: new for each test
def db(engine, schema):
    with Session(engine) as s:
        yield s
        s.rollback()                 # cleanup after each test
```

---

# A5 · Fixture scopes — performance vs. isolation

**What happens here:**

- `engine` is created **once**: all tests share the engine
- `schema` is set up and torn down **once per file**
- `db` is **fresh for each test**: `rollback()` discards *uncommitted* changes

> **Watch out:** If the code under test commits itself, state leaks despite `rollback()`. The robust approach: wrap the test in an outer transaction with a SAVEPOINT (`connection.begin()` + `begin_nested()`) and roll back the outer transaction at the end.

> **Trade-off:** Wider scope = built less often = **faster**, but riskier for isolation. The coarser the scope, the more fragile it is with respect to test order or parallelism.

---

# A5 · Fixture scopes — decision matrix

| Scope | When to use | Risk |
|-------|-------------|--------|
| `session` | Heavy setup operations (Docker container, engine, OAuth token) | Shared state between all tests |
| `module` | Data that may be shared within one file | Order dependencies |
| `class` | Sharing fixtures within a test class | Rarely needed |
| `function` (default) | Default. Isolation per test. | Somewhat slower |

---

# A5 · Fixture scopes — decision matrix

**Rule of thumb:**

- **Default = `function`**: the safest choice
- Only **widen** the scope for performance reasons
- When widening: **reliable teardown** (rollback, truncate, set up again)
- **Never** mutable shared state without cleanup

> **Debugging tip:** Flaky test? First switch back to `scope="function"`. If the flake disappears, the scope was to blame.

---

# A6 · Parametrize — many cases, one test

```python
import pytest
@pytest.mark.parametrize(
    "title,expected_status",
    [
        ("Shopping list", 201),           # valid title
        ("", 422),                        # empty → Pydantic min_length=1
        ("   ", 422),                     # whitespace only → DomainError in the service
        ("x" * 121, 422),                 # too long → Pydantic max_length=120
        ("x" * 120, 201),                 # boundary: exactly 120 characters is ok
        (None, 422),                      # field missing entirely → Pydantic required
    ],
    ids=["happy", "empty", "whitespace-only", "too-long", "boundary-ok", "field-missing"],
)
def test_create_note_validation(client, title, expected_status):
    payload = {} if title is None else {"title": title}
    assert client.post("/notes", json=payload).status_code == expected_status
```

---

# A6 · Parametrize — many cases, one test

> **Rule:** If you copy-paste the same test logic three times, parametrize it.

---

# A6 · Parametrize — what you gain

- **One** test, **six** assertions: clean, readable
- `ids=` gives tests meaningful names: `test_create_note_validation[too-long]`
- On failure, pytest shows you directly **which combination** broke
- New edge cases = **one** line in the `parametrize` tuple

**Combining — two parameters:**

```python
@pytest.mark.parametrize("method", ["GET", "POST"])
@pytest.mark.parametrize("path", ["/notes", "/users"])
def test_auth_required(client, method, path):
    # 2×2 = 4×
    assert client.request(method, path).status_code == 401
```

---

# A6 · 🚀 Stretch goal — parametrizing fixtures

**Problem:** You want to run the same test with different **fixture setups**
(e.g. "with user from DB", "with user from cache", "with user from LDAP") without writing 3 test functions.

With `indirect=True` the `parametrize` value does **not** go into the test, but into the **fixture**:

```python
@pytest.fixture
def db_with_note(db, request):
    db.add(Note(title=request.param))    # request.param = "alpha" / "beta"
    db.commit()
    return db

@pytest.mark.parametrize("db_with_note", ["alpha", "beta"], indirect=True)
def test_search(db_with_note, client):
    ...                                   # runs 2× with a different setup
```

---

# A6 · 🚀 Stretch goal — parametrizing fixtures

**When it makes sense:**

- Different **setup variants** per test (fixture data varies)
- Tests should focus on **behaviour**, not on setup details
- Backwards-compatible: without `indirect`, `parametrize` keeps doing its classic job

**When not:**

- When the test body differs (then you're better off with two tests)
- For people new to testing: the jump in indirection is cognitively hard

> Powerful, but a conceptual leap. Only use it once the simple `parametrize` is second nature.

---

# A7 · Test organisation

```
tests/
├── unit/
│   ├── test_note_service.py
│   └── test_validation.py
├── integration/
│   ├── conftest.py        # shared fixtures (client, db)
│   ├── test_notes_api.py
│   └── test_weather_integration.py
└── e2e/
    └── test_full_flow.py
```

**Tip:** `pytest.ini`:
```ini
[pytest]
markers =
    slow: marks tests as slow
    integration: marks integration tests
addopts = -ra -q
```

---

# A7 · Test coverage

```bash
pytest --cov=app --cov-report=term-missing
```

- **Coverage ≠ quality**: 100% can mean arbitrarily bad tests
- Realistic target: **70–85%**
- **Critical paths** should have 100% (auth, payments, domain rules)

> Missing lines often correlate with edge cases, a good signal for developers.

---
layout: end
---

# Next up: Chapter 7

## Benchmarking & scaling

> _"Measure, don't guess."_
