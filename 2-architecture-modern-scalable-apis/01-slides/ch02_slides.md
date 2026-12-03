---
layout: cover
title: "Ch02 — Architecture of Scalable APIs"
controls: false
fonts:
  sans: Lato
  mono: JetBrains Mono
  weights: '300,400,700,900'
---

# Architecture of modern, scalable APIs

**Modern Python APIs — Day 1, Chapter 2**

---

# Today

1. Why architecture at all?
2. **Layered architecture:** router · service · repository, then **task 1**
3. REST design principles as a quiz
4. OpenAPI / Swagger out of the box
5. Business vs. infrastructure logic
6. Cross-cutting: caching, rate limiting, auth
7. Exercise: flat script → layered API

---

# Single-file apps

**They start like this:**

```python
@app.post("/orders")
def create_order():
    data = request.get_json()
    if data["qty"] < 1:
        return {"error": "qty must be >= 1"}, 400
    conn = sqlite3.connect("orders.db")
    cur = conn.cursor()
    cur.execute("INSERT INTO orders (qty, sku) VALUES (?, ?)",
                (data["qty"], data["sku"]))
    order_id = cur.lastrowid
    conn.commit()
    # email ...
    # analytics ...
    return {"id": order_id}
```

**They end like this:** 800 lines, 12 endpoints, nobody wants to touch it.

---

# Symptoms of decay

- `app.py` has **> 500 lines**
- Business rules live **in the router**
- Every feature accesses the **DB** directly
- Tests need an **HTTP server + a real DB**
- Changes break in **unexpected places**

> **Diagnosis:** missing separation of concerns.

---
class: dense
---

# Layered architecture

```mermaid
flowchart TD
    R[Router<br/>HTTP · validation · auth] -->|calls| S[Service<br/>business logic · use cases]
    S -->|calls| Repo[Repository<br/>DB · external APIs]
    Repo -.->|does NOT know| S
    S -.->|does NOT know| R
    style R fill:#e3f2fd,stroke:#1976d2
    style S fill:#fff3e0,stroke:#f57c00
    style Repo fill:#f3e5f5,stroke:#7b1fa2
```

**The dependency rule:** **outside → inside**. No layer knows the layer above it (its caller).

---
class: denser
---

# Router layer

Responsible for:

- Receiving, parsing and validating HTTP requests
- Checking auth, applying rate limiting
- Calling the service
- Serialising the response, setting the status code

**NOT responsible for:**

- Business rules
- Database queries
- External API calls

```python
@router.post("/orders", status_code=201)
def create_order(cmd: CreateOrderCommand, svc: OrderService = Depends(get_service)):
    return svc.create(cmd)
```

> ℹ️ The FastAPI docs now recommend `svc: Annotated[OrderService, Depends(get_service)]`. The course uses the compact `= Depends(...)` style for readability.

---

# Service layer

Responsible for:

- **Business rules** ("an order with qty < 1 is invalid")
- Orchestrating several repositories
- Defining transactional units
- Firing events (if any)

---

# Service layer

Example:

```python
class OrderService:
    def __init__(self, orders: OrderRepository):
        self.orders = orders

    def create(self, cmd: CreateOrderCommand) -> Order:
        if cmd.qty < 1:
            raise DomainError("qty must be >= 1")
        order = Order(sku=cmd.sku, qty=cmd.qty)
        return self.orders.add(order)
```

> **The service knows nothing about HTTP.**

---

# Repository layer

Responsible for:

- Reading and writing data (DB, cache, external API)
- Formulating queries
- **No** business logic

---

# Repository layer

Example:

```python
class OrderRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(self, order: Order) -> Order:
        self.session.add(order)
        self.session.commit()
        return order

    def get(self, order_id: int) -> Order | None:
        return self.session.get(Order, order_id)
```

> Swappable: SQLite → Postgres → Mongo. Router & service stay the same.

---

# Errors across layers

Each layer speaks its **own error language**, and the router translates.

```python
# Domain (service)
class DomainError(Exception): ...
class OrderNotFound(DomainError): ...
class InvalidQuantity(DomainError): ...

# Router: translates domain → HTTP
@app.exception_handler(OrderNotFound)
async def order_not_found_handler(request, exc):
    return JSONResponse({"error": str(exc)}, status_code=404)

@app.exception_handler(InvalidQuantity)
async def invalid_quantity_handler(request, exc):
    return JSONResponse({"error": str(exc)}, status_code=422)
```

> **Rule:** No `HTTPException` in the service, no `DomainError` in the repository. The example and the sample solution translate with `try/except` in the route; the central handler only pays off with many routes.

---

# Data flow of a request

```mermaid
sequenceDiagram
    autonumber
    participant C as Client
    participant R as Router
    participant S as Service
    participant Repo as Repository
    participant DB as DB
    C->>R: POST /orders {qty:3, sku:"A1"}
    R->>S: validates → svc.create(cmd)
    S->>Repo: business rule OK → add(order)
    Repo->>DB: INSERT INTO orders
    DB-->>Repo: id=42
    Repo-->>S: Order(id=42)
    S-->>R: Order
    R-->>C: 201 Created · OrderOut
```

---

# Measurable benefits

| What? | Without layers | With layers |
|------|-----------|-----------|
| Testing business logic | HTTP + DB needed | Service directly, no I/O |
| Swapping the database | Full rewrite | Only adapt the repository |
| Second frontend (CLI) | Impossible without duplication | Reuse the service |
| New dev | "Where do I start?" | Clear structure |

> Architecture is not an end in itself: it **makes later changes easier**.

---

# Your turn: task 1

Open `03-exercises/starter/app.py`, the flat notes API from the exercise (~60 lines).

Put a comment after each line or block saying where it belongs:

```python
_notes: dict[int, dict] = {}               # Repo
if not note.title.strip():                 # S
    raise HTTPException(422, "...")        # R
```

- `# R` = router (HTTP), `# S` = service (business rule), `# Repo` = repository (storage)
- Lines that mix two layers get both markers, e.g. `# S + R`

> This is your map for the exercise after the break.

<div class="badge badge-do">✍️ Your turn · 5 min</div>

---

# Quiz: REST or not?

Thumbs up or down, then reveal:

<v-clicks>

1. `POST /deleteUser?id=42` → ❌ verb in the URL. Better: `DELETE /users/42`
2. `PUT /orders/42` twice with the same body → ✅ idempotent, same end state
3. The server remembers the client's "current page" in the session → ❌ not stateless
4. `POST /orders` with an invalid quantity → `200 {"error": "qty"}` → ❌ error with a 2xx
5. `DELETE /notes/7` → `204 No Content` → ✅

</v-clicks>

**The principles behind it:** resources instead of verbs · methods by semantics · stateless · idempotency · meaningful status codes · (optional) HATEOAS

---

# Resources — nouns

**Bad:**
```
GET  /getUserById?id=42
POST /deleteUser
POST /updateUserEmail
```

**Good:**
```
GET    /users/42
DELETE /users/42
PATCH  /users/42   { "email": "new@x.com" }
```

> The URL **describes** the resource, the method **defines** the action.

---

# HTTP methods cheat sheet

| Method | Purpose | Idempotent | Body |
|---------|-------|:---:|:---:|
| `GET` | read resource(s) | ✅ | no |
| `POST` | create a new resource | ❌ | yes |
| `PUT` | replace a resource completely | ✅ | yes |
| `PATCH` | change a resource partially | ⚠️ | yes |
| `DELETE` | delete a resource | ✅ | usually no |
| `HEAD` | like GET, headers only | ✅ | no |
| `OPTIONS` | Allowed Methods | ✅ | no |

---

# Idempotency in action

**Not idempotent** (POST twice → two orders):

```
POST /orders { "qty": 3 }   → 201 Order #1
POST /orders { "qty": 3 }   → 201 Order #2
```

**Idempotent** (PUT twice → same end state):

```
PUT /orders/42 { "qty": 5 }   → 200 qty == 5
PUT /orders/42 { "qty": 5 }   → 200 qty == 5
```

> Idempotency matters for **retries** after network errors.

---

# Status codes — overview

| Range | Meaning | Typical codes |
|---------|-----------|----------------|
| **2xx** | Success | `200 OK`, `201 Created`, `204 No Content` |
| **3xx** | Redirect | `301 Moved`, `304 Not Modified` |
| **4xx** | Client error | `400`, `401`, `403`, `404`, `409 Conflict`, `422` |
| **5xx** | Server error | `500`, `502 Bad Gateway`, `503`, `504 Gateway Timeout` |

> **Rule of thumb:** 2xx = OK · 4xx = your fault · 5xx = our fault.

---

# Status codes — common mistakes

- **`200` for everything, even errors**
  Clients see "OK" although the response carries an error body, and monitoring only sees green.

- **`500` when `422 Unprocessable Entity` is meant**
  **Never** return invalid-input errors as 500: alerts fire and on-call wakes up for nothing.

- **Mixing up `401` and `403`**
  `401 Unauthorized` = *not authenticated* (please log in).
  `403 Forbidden` = *authenticated, but not authorised*.

- **`200` instead of `201`/`204`**
  `POST` → `201 Created` · `DELETE` → `204 No Content`. The semantics help caches, clients and docs.

- **`404` vs. `410`**
  `404` = unknown · `410 Gone` = was there once, now gone. A clear signal for deprecations.

> **Rule:** The status code is part of the API contract, just like a type signature.

---

# OpenAPI / Swagger

**OpenAPI** = standard for describing REST APIs (YAML/JSON).

What you get:

- **Swagger UI** — interactive browser docs
- **ReDoc** — reader-friendly docs
- **Code generators** — clients in TS/Python/Java straight from the spec

**FastAPI:** everything out of the box.
**Flask:** via Flask-Smorest / apispec.

---
class: dense
---

# OpenAPI in FastAPI

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Orders API", version="1.0.0")

class OrderIn(BaseModel):
    sku: str
    qty: int

class OrderOut(OrderIn):
    id: int

@app.post("/orders", status_code=201,
          response_model=OrderOut,
          tags=["orders"],
          summary="Create a new order")
async def create_order(order: OrderIn):
    ...
```

→ `/docs` shows the **complete schema** automatically.

---

# Business vs. infrastructure

**Business (domain):**
- Rules that make up the product
- "An invoice for €0 is invalid"
- Stable, long-term invariants

**Infrastructure:**
- HTTP, DB, cache, external APIs
- Swappable, versionable
- No product meaning per se

> **Goal:** If you replace Postgres with Cassandra tomorrow, the business code stays unchanged.

---

# Dependency inversion — the problem

**Naive:** the service creates its dependencies itself.

```python
class OrderService:
    def __init__(self):
        self.db = PostgresConnection(...)  # direct coupling
```

Consequences:

- **Test** = needs a real Postgres
- **DB change** = adapt the service code
- **Second environment** (CLI, worker) repeats the same coupling
- **No composition**: the lifecycle belongs to the service

> The problem: the service **knows too much** about its environment.

---

# Dependency inversion — the solution

**Better:** the service receives an **interface** as a dependency and no longer knows the DB.

```python {1|3-6|8-10}
from typing import Protocol

class OrderRepository(Protocol):
    """Structural interface: any class with these methods 'fits'."""
    def add(self, order: Order) -> Order: ...
    def get(self, order_id: int) -> Order | None: ...

class OrderService:
    def __init__(self, repo: OrderRepository):
        self.repo = repo
```

- **Protocol** (PEP 544) = structural interface: any class with a matching signature satisfies it
- Prod: `OrderService(PostgresOrderRepo(...))`
- Test: `OrderService(FakeOrderRepo())` — no mock framework

---

# Cross-cutting concerns

Across all layers:

- **Logging & tracing** — per request, independent of the endpoint
- **Caching** — HTTP cache headers, Redis, `@lru_cache`
- **Rate limiting** — per IP, per user, per endpoint
- **Authentication** — bearer token, session, API key
- **CORS** — headers for browser clients

**Implementation:**
- Flask: middleware, before/after request hooks
- FastAPI: ASGI middleware, dependencies

---
class: dense
---

# Caching levels

```mermaid
flowchart LR
    C[Client] --> CDN[CDN<br/>HTTP cache]
    CDN --> API[API process]
    API --> RC[(Redis<br/>shared)]
    API --> LRU[lru_cache<br/>in-process]
    API --> DB[(DB)]
    style CDN fill:#e8f5e9,stroke:#388e3c
    style RC fill:#fff3e0,stroke:#f57c00
    style LRU fill:#f3e5f5,stroke:#7b1fa2
```

> **Order when reading:** CDN → in-process `lru_cache` → Redis → DB. Each level catches traffic before the more expensive one is reached.

---

# Authentication — preview

Chapter 8 goes deeper:

- **API keys** — simple, for internal services
- **JWT bearer tokens** — standard for public APIs
- **OAuth 2.0** — for third-party logins
- **Session cookies** — for classic web apps

> In the architecture, auth is a **dependency** or **middleware**, not business logic.

---

# Warning signs — layer violations

- SQL queries directly in the router ❌
- HTTP responses (e.g. `abort(404)`) in the service ❌
- `print()` debugging in the repository ❌ — structured `logging` is legitimate as a cross-cutting concern (see the cross-cutting slide)
- Business rules that only exist in validation schemas ❌
- A "god service" that knows everything ❌

**Heuristic:** If you can't explain *why* this code is in this layer, it probably belongs somewhere else.

---

# Key takeaways

- Architecture = **separation of concerns**
- Three standard layers: **Router · Service · Repository**
- **Dependencies only point inwards** (outside knows inside, never the other way round)
- REST principles: resources, HTTP methods, status codes
- OpenAPI **for free** with FastAPI, **extension-based** with Flask
- Cross-cutting via middleware or dependencies

---

# Exercise — 30 minutes

The folder `03-exercises/starter/` contains the flat notes API you marked up in task 1. See `03-exercises/ch02_exercise.md`:

1. ~~Mark the layers~~ (already done; your `# R`/`# S`/`# Repo` comments help now)
2. **Split it up** into `app/`: models, repository, service, dependencies, router, `main.py`;
   the repository singleton is called `_repo` in `app/dependencies.py`
3. Make sure `pytest` stays **green, unchanged**

Collapsible tips are in the exercise file.

**Stretch goals:** `PUT /notes/{id}` (idempotent) · `SqliteNoteRepository` without changing service and router

<div class="badge badge-thread">🧵 Notes API · step 1</div>
<div class="badge badge-do">✍️ Your turn · 25 min</div>

---
layout: section
---

# 🎁 Annex — Caching & rate limiting

*For reading later, or if there is time left after the exercise.*

---

# Caching levels — TTL & use cases

| Level | Cache type | Typical TTL | When to use |
|-------|-----------|----------|-------------|
| **CDN** | public responses | minutes–hours | static assets, anonymous GETs |
| **Application** | Redis (shared) | seconds–minutes | user sessions, query results, rate counters |
| **In-process** | `functools.lru_cache` | process lifetime | config, lookup tables, pure functions |

**Trade-offs:**

- **CDN**: cheap, but only for *truly public* data, since cache keys don't take user IDs into account
- **Redis**: shared across all workers/replicas: consistent, but a network hop
- **In-process**: no network, but **per worker**: quickly inconsistent, never for user data

> **Rule of thumb:** Caching is always a trade-off between **freshness** and **load**. Choose the TTL deliberately, document invalidation.

---
layout: two-cols-header
class: denser
---

# Rate limiting

::left::

## Flask — `flask-limiter`

```python
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["100/minute"],
)

@app.route("/search")
@limiter.limit("10/second")
def search():
    ...
```

- Global default + per-route override
- Storage: in-memory / Redis / Memcached

::right::

## FastAPI — SlowAPI

```python
from fastapi import Request
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(
    RateLimitExceeded, _rate_limit_exceeded_handler)

@app.get("/search")
@limiter.limit("10/second")
async def search(request: Request):
    ...
```

- Built on `flask-limiter` → same syntax
- Shared storage for multiple workers (chapter 8)

---
layout: end
---

# Next up: Chapter 3

## Asynchronous processing & performance tuning

> _"Async doesn't make anything faster. It makes waiting time productive."_

