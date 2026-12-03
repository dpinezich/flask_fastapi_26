---
layout: cover
title: "Ch08 — Production Best Practices"
controls: false
fonts:
  sans: Lato
  mono: JetBrains Mono
  weights: '300,400,700,900'
---

# Production Best Practices

**Modern Python APIs — Day 2, Chapter 8**

---

# The finish line

You have learnt:

- Framework choice, architecture, async
- REST CRUD with SQLAlchemy
- Pydantic & OpenAPI
- Testing & mocking
- Benchmarking & scaling

**Now:** the production hygiene standard.

> **Guiding question for this chapter:** it is 3 a.m. and your API is throwing errors.
> How do you notice, and how do you find the one request that failed?

---

# Observability: the 3 pillars

```mermaid
flowchart TD
    subgraph L[LOGS · structlog]
        direction TB
        L1[Events · JSON]
        L2["'Why is this broken?'"]
    end
    subgraph M[METRICS · Prometheus]
        direction TB
        M1[Numbers over time]
        M2["'How much load?'"]
    end
    subgraph T[TRACES · OpenTelemetry]
        direction TB
        T1[Path through services]
        T2["'Where did it spend the most time?'"]
    end
    style L fill:#e3f2fd,stroke:#1976d2
    style M fill:#fff3e0,stroke:#f57c00
    style T fill:#f3e5f5,stroke:#7b1fa2
```

> **No single pillar is enough on its own; they complement each other.**

---

# Structured logging — why?

Unstructured:

```
User 42 has purchased 3 items for $129.99
```

Structured (JSON):

```json
{"event": "purchase", "user_id": 42, "items": 3, "amount": 129.99,
 "currency": "USD", "ts": "2026-04-21T12:34:56Z"}
```

- grep is not enough → structured fields become searchable
- can be aggregated straight away in Elasticsearch / Loki / Datadog
- order & format are consistent, not down to gut feeling

---

# structlog — FastAPI setup

```python {3|6|7-9|14-15}
import structlog, logging

logging.basicConfig(format="%(message)s", level=logging.INFO)
structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ],
)

log = structlog.get_logger()
log.info("note_created", note_id=1, user_id=42)
```

> Key-value pairs (`note_id=1, user_id=42`) become structured log fields.

---

# structlog — output & dev setup

**Produces** (production, JSON):

```json
{"event": "note_created", "note_id": 1, "user_id": 42,
 "level": "info", "timestamp": "2026-04-21T12:34:56Z"}
```

**Readable locally** (`ConsoleRenderer` instead of `JSONRenderer`):

```
2026-04-21T12:34:56 [info  ] note_created   note_id=1 user_id=42
```

---

# structlog — output & dev setup

**Switch depending on the environment:**

```python
is_prod = os.getenv("APP_ENV") == "production"
renderer = (
    structlog.processors.JSONRenderer()
    if is_prod
    else structlog.dev.ConsoleRenderer(colors=True)
)

structlog.configure(processors=[..., renderer])
```

- **Prod:** JSON → Elasticsearch / Loki / Datadog
- **Dev:** coloured console → logs readable in the terminal
- Same log call in the code, different rendering

---

# Request ID: tying log lines together

Problem: 10 log lines, which ones belong to which request?

Middleware approach:

```python {3|4|5-8|9-12}
@app.middleware("http")
async def add_request_id(request, call_next):
    rid = request.headers.get("X-Request-ID") or str(uuid4())
    structlog.contextvars.bind_contextvars(request_id=rid)
    response = None
    try:
        response = await call_next(request)
        return response
    finally:
        if response is not None:
            response.headers["X-Request-ID"] = rid
        structlog.contextvars.clear_contextvars()  # on exceptions too
```

Now **every** log entry of the request carries the same ID.

---

# Your turn: JSON log

In the starter (terminal 1, course folder):

```bash
cd 8-best-practices/03-exercises/starter
cp .env.example .env
uvicorn app.main:app --reload --port 5701
```

In `app/main.py`, function `create_note`, fill in the line marked `# TODO Your turn`:

```python
log.info("note_created", note_id=note.id)
```

Create a note (terminal 2) and compare the log lines in terminal 1:

```bash
curl -s -X POST 127.0.0.1:5701/v2/notes \
  -H "Content-Type: application/json" \
  -d '{"title": "Test", "body": "Hello"}'
```

<div class="badge badge-do">✍️ Your turn · 4 min</div>

---

# Prometheus — the 4 golden signals

Google SRE Book:

<v-clicks>

1. **Latency** — duration per request (p95, p99)
2. **Traffic** — requests per second
3. **Errors** — error rate
4. **Saturation** — CPU, memory, queue depth

</v-clicks>

<v-click>

Measure all 4 and alert on all 4.

</v-click>

<v-click>

> **Latency without traffic is blind, errors without saturation explain nothing.**

</v-click>

---

# prometheus-client — instrumentation

```python {all|8-10|11-12|14-16}
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

REQUESTS = Counter("http_requests_total", "Total", ["method", "path", "status"])
DURATION = Histogram("http_request_duration_seconds", "Duration", ["path"])

@app.middleware("http")
async def metrics(request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    route = request.scope.get("route")                   # set by the routing
    path = route.path_format if route else "unmatched"   # /notes/{id}, not /notes/1
    DURATION.labels(path).observe(time.perf_counter() - start)
    REQUESTS.labels(request.method, path, response.status_code).inc()
    return response

@app.get("/metrics", include_in_schema=False)
def metrics_endpoint():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
```

---

# prometheus-client — instrumentation

- **Label cardinality:** route template (`/notes/{id}`) instead of the raw path, otherwise every ID becomes its own time series
- **`/metrics` as a route**, not `app.mount("/metrics", make_asgi_app())`: the mount answers with a 307 to `/metrics/`, and `curl` without `-L` sees nothing
- **Multiple workers** (gunicorn / `uvicorn --workers`): set `PROMETHEUS_MULTIPROC_DIR` + `MultiProcessCollector`, otherwise `/metrics` only shows the counters of a single worker

---

# Configuring CORS correctly

Browser-only rule: the frontend at `https://app.example.com` is not allowed
to call `https://api.example.com` automatically.

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://app.example.com"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["*"],
)
```

> ⚠️ **`allow_origins=["*"]` + `allow_credentials=True` is a security hole: never use it.**
> Starlette then mirrors the request's origin and sets `Allow-Credentials: true`,
> for the preflight **and** for simple requests that carry a cookie. Any website can
> send requests on behalf of logged-in users and read the responses.

---

# Authentication: the options

| Mechanism | Where to use it | Pros/cons |
|-------------|--------------|----------------|
| **API key** | S2S, internal calls | simple, but no expiry and no user identity |
| **Basic Auth** | never in production | plain-text credential |
| **JWT**        | SPA, mobile | stateless, but revocation is hard |
| **OAuth2 + OIDC** | public | standard, but complex |
| **mTLS**      | service mesh | secure, ops overhead |

Rule of thumb:

- public + users → OIDC (Keycloak, Auth0, Azure AD)
- internal S2S → short-lived JWT or mTLS

---

# FastAPI + JWT (Bearer)

```python
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
import jwt

oauth2 = OAuth2PasswordBearer(tokenUrl="token")

def current_user(token: str = Depends(oauth2)):
    try:
        payload = jwt.decode(token, SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(
            401, "invalid token",
            headers={"WWW-Authenticate": "Bearer"},  # RFC 6750
        )
    return payload["sub"]

@app.get("/me")
def me(user = Depends(current_user)):
    return {"user": user}
```

---

# JWT pitfalls

<v-clicks>

- **No expiration**: the token is valid forever; leak = permanent access
- **HS256 with a weak secret**: brute-forced in minutes; better **32+ random bytes**
- **None algorithm bug**: `alg: "none"` accepted in old libs; **always pin the algorithm explicitly**
- **No refresh tokens**: the user has to log in again after the token expires
- **Revocation**: JWT is stateless → early revocation only with a server-side **denylist (e.g. Redis)**; only introduce it if you really need it
- **Claims in the frontend**: Base64 ≠ encryption; **never put sensitive data** in the payload
- **python-jose**: unmaintained (CVE-2024-33663/-33664), but old tutorials still recommend it; use **PyJWT**

</v-clicks>

> **Rule:** short-lived JWT (15 min) + long-lived refresh token (days); the refresh token can be revoked server-side.

---
class: denser
zoom: 0.92
---

# Issuing a JWT correctly

```python {5-6|11-16|18|20-26}
from datetime import datetime, timedelta, timezone
import os
import jwt

SECRET = os.environ["JWT_SECRET"]  # >= 32 random bytes, from the environment
# Generate: python -c "import secrets; print(secrets.token_urlsafe(32))"

def create_access_token(user_id: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "iat": now,
        "exp": now + timedelta(minutes=15),
        "iss": "api.example.com",
        "aud": "api-clients",
    }
    return jwt.encode(payload, SECRET, algorithm="HS256")

def verify(token: str) -> dict:
    return jwt.decode(
        token, SECRET,
        algorithms=["HS256"],       # PIN the algorithm
        audience="api-clients",
        issuer="api.example.com",
    )
```

- **`iat`** (issued-at) + **`exp`** (expiry) + **`iss`** (issuer) + **`aud`** (audience)
- `algorithms=["HS256"]` as a **list**: prevents algorithm confusion attacks

---

# Your turn: read a token

A token, issued with a secret you don't know:

```bash
TOKEN=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.\
eyJzdWIiOiJhbGljZSIsInJvbGUiOiJhZG1pbiIsImV4cCI6MTc5ODc2MTYwMH0.\
G8CBASqQ8DR1Jkan27oBOLRtAgOdSgVDwo1a8x6zyPc
```

Decode the middle part, without the secret and without a network:

```bash
python -c 'import base64, json, sys
p = sys.argv[1].split(".")[1]
print(json.loads(base64.urlsafe_b64decode(p + "==")))' "$TOKEN"
```

<v-click>

`{'sub': 'alice', 'role': 'admin', 'exp': 1798761600}`: anyone can read the content.
The signature protects against **changes**, not against **reading**.

</v-click>

<div class="badge badge-do">✍️ Your turn · 2 min</div>

---

# 12-Factor config with pydantic-settings

**The `.env` file** (never commit it to the repo):

```
DATABASE_URL=postgresql://...
SECRET_KEY=change-me
LOG_LEVEL=INFO
CORS_ORIGINS=["https://app.example.com","https://admin.example.com"]
```

> pydantic-settings expects list fields (`list[str]`) as **JSON** in the `.env`.

---

# 12-Factor config with pydantic-settings

**Typed settings class:**

```python
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import SecretStr

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str
    secret_key: SecretStr
    log_level: str = "INFO"
    cors_origins: list[str] = []     # JSON list in .env → parsed

settings = Settings()
```

---

# 12-Factor config — best practices

**pydantic-settings features:**

- **Automatic parsing:** `CORS_ORIGINS=["a","b","c"]` (JSON) → `list[str]`
  - *comma-separated (`a,b,c`) crashes with `SettingsError`; that would need a custom validator*
- **Nested config:** `DB__HOST=localhost` → `settings.db.host` with `env_nested_delimiter="__"`
- **Multi-file:** `env_file=(".env", ".env.local")`: later ones override earlier ones
- **`SecretStr`:** masked as `**********` in `repr()` and logs
- **Prefixes:** `env_prefix="APP_"` → only variables with the `APP_` prefix are read

---

# 12-Factor config — best practices

**Production rules:**

- **Secrets** from **Vault / SSM / GCP Secret Manager**, not from `.env` files
- Commit **`.env.example`** (without values) → shows colleagues what is needed
- **Config validation** at startup: `Settings()` raises an error straight away if there are problems
- **One** settings object via `@lru_cache` for the whole app

> 👉 **Chapter 6** showed settings for testing — here it's about secrets and production.

---

# Lifespan — handling start & stop cleanly

Instead of `@app.on_event("startup")` (deprecated):

```python
from contextlib import asynccontextmanager

from redis import asyncio as redis

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    app.state.redis = redis.from_url(settings.redis_url)
    app.state.db_engine = create_async_engine(settings.database_url)
    yield
    # Shutdown
    await app.state.redis.aclose()
    await app.state.db_engine.dispose()

app = FastAPI(lifespan=lifespan)
```

---

# Lifespan — handling start & stop cleanly

Instead of `@app.on_event("startup")` (deprecated):

- **One-off initialisation** of pools, clients, caches
- **Clean shutdown**: important for in-flight requests
- Activate it in tests with `with TestClient(app) as client:` (chapter 6!)

---

# GitHub Actions — CI pipeline

```yaml
name: CI
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ["3.11", "3.12", "3.13", "3.14"]
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with: {python-version: "${{ matrix.python-version }}", cache: pip}
      - run: pip install -r requirements.txt   # incl. ruff, mypy, pytest
      - run: ruff check .
      - run: mypy app
      - run: pytest -q
```

---

# GitHub Actions — CI pipeline

Additions:

- `mypy` blocks the build here; with existing code, start with `continue-on-error: true`
- `cache: pip` in `setup-python` (or `actions/cache` for uv)
- Put coverage into the build
- `actions/upload-artifact` for reports

---

# Without a network: a CI run as text

This is the job `test (3.14)` for the sample solution, step by step:

```text
✓ Set up job
✓ Run actions/checkout@v5
✓ Run actions/setup-python@v6        python-version: 3.14, cache: pip
✓ Install    pip install -r requirements.txt
✓ Lint       ruff check .     →  All checks passed!
✓ Types      mypy app         →  Success: no issues found in 9 source files
✓ Tests      pytest -q        →  11 passed in 1.13s
```

Reproduce it locally, in the folder `8-best-practices/04-solutions/ch08_solution/`:

```bash
ruff check . && mypy app && pytest -q
```

---

# Deployment gate

```yaml
  build:
    needs: test
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    permissions: {contents: read, packages: write}
    steps:
      - uses: actions/checkout@v5
      - uses: docker/login-action@v3
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}
      - uses: docker/build-push-action@v6
        with:
          push: true
          tags: ghcr.io/${{ github.repository }}:${{ github.sha }}
```

Secrets via GitHub → never in the repository! Log in with `docker/login-action`, not `echo $TOKEN | docker login`.

---
layout: two-cols-header
class: dense
---

# Production checklist (1/2)

::left::

## Observability

- [ ] Structured logging (JSON) with request ID
- [ ] `/metrics` + 4 golden signals (latency, traffic, errors, saturation)
- [ ] OpenTelemetry traces, W3C Trace Context
- [ ] Log level controllable via env
- [ ] Sentry / error tracking connected

::right::

## Security

- [ ] CORS only for known origins · no `*` with credentials
- [ ] Security headers (CSP, HSTS, X-Frame-Options, X-Content-Type-Options)
- [ ] Auth (JWT + `exp` + revocation strategy) or OIDC
- [ ] Rate limiting with shared storage (Redis) on sensitive routes
- [ ] Secrets from Vault/SSM, not from `.env` in production
- [ ] Dependency scanning (pip-audit, Dependabot, Snyk)
- [ ] Container scanning (Trivy, Grype) in CI

---
layout: two-cols-header
---

# Production checklist (2/2)

::left::

## Operations

- [ ] `/livez` simple · `/readyz` checks dependencies
- [ ] Stateless, horizontally scalable (chapter 7)
- [ ] Alembic migrations, deployable in a backwards-compatible way
- [ ] Dockerfile: multi-stage · non-root · healthcheck
- [ ] Lifespan for clean startup/shutdown
- [ ] PgBouncer in front of the DB with > 5 replicas

::right::

## Process

- [ ] Config via 12-Factor / pydantic-settings
- [ ] API versioning + deprecation/sunset policy
- [ ] CI: lint + type + test green before merge
- [ ] Image tag = commit SHA (Git-based rollback)
- [ ] pre-commit hooks active locally
- [ ] Runbooks for typical incidents

> **Tick off what's already there. The gaps are your roadmap.**

---

# Exercise — wrap-up (22 min)

Starter: `8-best-practices/03-exercises/starter/` (running since "Your turn: JSON log").
Done when `pytest -q` is green there. Tips: `03-exercises/ch08_exercise.md`

**Core:**

1. Request ID middleware with structlog
2. `/metrics` as a route with prometheus-client
3. JWT auth on `POST`/`PATCH`/`DELETE /v2/notes` (only logged-in users may write)

**Stretch goals:**

- A: `CORSMiddleware` for `http://localhost:3000`
- B: GitHub Actions workflow with ruff + pytest
- C: `/v1/notes` with Deprecation/Sunset headers

<div class="badge badge-thread">🧵 Notes API · step 4</div>
<div class="badge badge-do">✍️ Your turn · 22 min</div>

---
layout: section
---

# 🎁 Annex — Bonus topics

*Only look at these if there is time left at the end of the core block, or as
self-study after the course.*

---

# Annex — Contents

| # | Topic | Slides |
|---|-------|--------|
| A1 | OpenTelemetry — distributed tracing | 5 |
| A2 | API versioning + deprecation | 4 |
| A3 | Security headers | 2 |
| A4 | Rate limiting for production | 3 |
| A5 | Database migrations with Alembic | 2 |
| A6 | Dockerfile — multi-stage + non-root | 2 |
| A7 | pre-commit hooks | 2 |
> Each section is self-contained, so you can pick out individual ones.

---

# A1 · OpenTelemetry — distributed tracing

Traces show the **path** of a request through several services:

```mermaid
gantt
    title Trace — POST /order (45 ms total)
    dateFormat X
    axisFormat %s ms
    section order-svc
    HTTP handler   :a1, 0, 45
    section DB
    SELECT user    :a2, 0, 12
    section billing-svc
    charge()       :a3, 12, 37
    Stripe API     :crit, a4, 15, 37
    section notify-svc
    send-mail      :a5, 37, 40
```

→ **Stripe API (22 ms)** is the bottleneck, and you only see it in a trace.

---

# A1 · W3C Trace Context — the standard header

So that traces can be stitched together **across services**:

```http
traceparent: 00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01
             │   └── trace-id ───────────────────┘ └── span-id ─┘
             │                                                    └── flags
             └── version
```

---

# A1 · W3C Trace Context — the standard header

- **`trace-id`** identifies the whole request flow (same ID in all services)
- **`span-id`** identifies the current span
- OTel instrumentation reads & writes this header **automatically**
- Your frontend / API gateway should be the **first** to set it

> Without the `traceparent` header OTel shows every service call as **its own isolated trace**; the connection is lost.

---

# A1 · W3C Trace Context — FastAPI setup

Configure it once; after that every incoming/outgoing request carries `traceparent` automatically:

```python
from opentelemetry import trace
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor

# Incoming requests: reads traceparent, creates a server span
FastAPIInstrumentor.instrument_app(app)

# Outgoing httpx calls: writes traceparent into the request header
HTTPXClientInstrumentor().instrument()

# DB queries: their own spans in every trace
SQLAlchemyInstrumentor().instrument(engine=engine)
```
---

# A1 · W3C Trace Context — FastAPI setup

- Auto-instrumentation for ~20 libs (requests, redis, kafka, celery, …)
- **Exporter** separately: OTLP → Jaeger, Tempo, Datadog, Honeycomb
- Set the sample rate in the producer (e.g. 10% in production)

> **Remember:** no instrumentation, no traces; no exporter, no visibility; no sampling, no control over costs.

---

# A2 · API versioning

Three strategies:

- **URL versioning**: `/v1/notes`, `/v2/notes` (the most common)
- **Header versioning**: `Accept: application/vnd.api.v2+json`
- **Query param**: `/notes?v=2` (not recommended)

Recommendation for new APIs: URL versioning.

```python
v1 = APIRouter(prefix="/v1")
v2 = APIRouter(prefix="/v2")
app.include_router(v1); app.include_router(v2)
```

---

# A2 · Deprecation — the headers

**From the moment of the announcement** two headers are set:

```http
HTTP/1.1 200 OK
Deprecation: @1798761600
Sunset: Thu, 01 Jul 2027 00:00:00 GMT
Link: <https://api.example.com/v2/notes>; rel="successor-version"
```

- **`Deprecation`** = deprecated from when (**RFC 9745**, March 2025): Unix timestamp as a *Structured Field Date* (`@1798761600` = 1 Jan 2027)
- **`Sunset`** = shutdown date (**RFC 8594**): classic HTTP date
- **`Link` with `rel="successor-version"`** = pointer to the new version
- Between the two dates: at least **3–6 months** of transition period

> Clients can evaluate these headers and warn users ("this API is retired on 1 Jul 2027").

---

# A2 · Deprecation — the process

1. **Launch the new version**, keep fully supporting the old version
2. Set the **Deprecation header** + update the docs ("v1 is deprecated")
3. Publish a **migration guide** (changes, timeline)
4. **Monitor usage** via metrics: requests per version, per client
5. **Communicate**: email, banner in Swagger UI, release notes
6. **Shut down** when traffic < 1% or the sunset date is reached:
   - HTTP **410 Gone** for 30 days (says: "was here, is gone")
   - After that HTTP **404** (no hint any more)

---

# A2 · Deprecation — the process

**Anti-patterns:**

- ❌ Hard shutdown without a Sunset header
- ❌ Sunset date without a migration guide
- ❌ Never monitored → didn't know that important customers were still using v1
- ❌ Skipping 410 and going straight to 404 → clients guess whether the URL is wrong or gone

> **Remember:** deprecation is a **process**, not a commit.

---

# A3 · Security headers

Standard set for every public API:

```python
@app.middleware("http")
async def security_headers(request, call_next):
    resp = await call_next(request)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    resp.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    resp.headers["Content-Security-Policy"] = "default-src 'self'"
    return resp
```

---

# A3 · Security headers — what do they protect against?

| Header | Protects against | Effect |
|--------|-------------|---------|
| `X-Content-Type-Options: nosniff` | MIME sniffing attacks | browser doesn't guess the content type |
| `X-Frame-Options: DENY` | clickjacking | iframe embedding forbidden |
| `Strict-Transport-Security` | SSL downgrade attacks | enforces HTTPS for 1 year |
| `Content-Security-Policy` | XSS, code injection | only load allowed resource sources |
| `Referrer-Policy` | information leaks | no cross-origin `Referer` |

**Pitfalls for JSON APIs** (scorecard for your public API: `securityheaders.com`):

- **CSP** with `default-src 'self'` breaks **Swagger UI / ReDoc** (CDN assets) → configure it granularly or `docs_url=None, redoc_url=None` in prod
- Only enable **HSTS** once **all** subdomains really support HTTPS
- **X-Frame-Options** also prevents embedding in your *own* pages

---
class: denser
---

# A4 · Rate limiting for production

Chapter 2 showed the pattern; production adds two requirements:

```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

limiter = Limiter(
    key_func=get_remote_address,
    storage_uri="redis://redis:6379",   # Shared storage
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.post("/login")
@limiter.limit("5/minute")
async def login(request: Request, ...): ...
```

- **Shared storage** (Redis) instead of in-memory → works behind a load balancer
- **Per-endpoint limits** for sensitive routes (`/login`, `/password-reset`)
- Standard response: **429 Too Many Requests** + `Retry-After` header

---

# A4 · Rate limiting — key strategies

**Per IP** (default via `get_remote_address`); behind a CDN/LB: read the client IP from `X-Forwarded-For`.

**Per user** (for authenticated routes):

```python
def by_user(request: Request) -> str:
    user = request.state.user
    return f"user:{user.id}" if user else get_remote_address(request)

limiter = Limiter(key_func=by_user, storage_uri="redis://...")
```

**Per API key** (for S2S APIs):

```python
def by_api_key(request: Request) -> str:
    return request.headers.get("X-API-Key", "anonymous")
```

---

# A4 · Rate limiting — comparison

| Strategy | When to use it | Bypass risk |
|-----------|-------------|---------------|
| **Per IP** | public endpoints, login | NAT, proxies → false positives |
| **Per user** | after auth, sensitive actions | user takes a second account |
| **Per API key** | S2S, partner APIs | key leak → issue a new one |

> **In practice:** combine them: per IP before auth (login brute force), per user after auth (spam protection, API quota). And always respond with `429 + Retry-After` header.

---

# A5 · Database migrations: Alembic

SQLAlchemy knows the schema, but who takes care of **clean updates** in production?

```bash
# Initialise once
alembic init migrations

# Generate a migration from the current model state
alembic revision --autogenerate -m "add priority to notes"

# Apply (production: from within the deployment job)
alembic upgrade head

# One revision back (for a hotfix rollback)
alembic downgrade -1
```

> **Anti-pattern:** `Base.metadata.create_all()` in production. That's for tests.

---
layout: two-cols-header
class: denser
---

# A5 · Alembic — rules for production

::left::

**Hygiene:**

- **Every** schema change = **one** migration (never `ALTER TABLE` directly)
- Migrations are **committed** and **reviewed**, like code
- **No** data migrations + schema migrations in the same revision

**Tooling:**

- Check `--autogenerate`: it likes to forget indexes, checks, defaults
- In CI: `alembic check` → fails if models ↔ migrations diverge
- Migration reviews like code reviews: a second pair of eyes per PR

::right::

**Zero-downtime deployments:**

- Deploy in a **backwards-compatible** way: the old app must run on the new schema
- New column first as **NULLABLE**, later as **NOT NULL** in a follow-up release
- Renaming a column = two migrations: (1) new column + backfill, (2) remove the old one
- Create indexes **concurrently** (`CREATE INDEX CONCURRENTLY` in Postgres), otherwise lock

> **Deployment order:** (1) apply the migration, (2) start the new app version. Not the other way round.

---
class: dense
---

# A6 · Dockerfile — minimal + secure

```dockerfile
# syntax=docker/dockerfile:1.7
FROM python:3.12-slim AS builder
WORKDIR /app
COPY requirements.txt .
RUN python -m venv /venv && /venv/bin/pip install --no-cache-dir -r requirements.txt

FROM python:3.12-slim
WORKDIR /app
COPY --from=builder /venv /venv
ENV PATH="/venv/bin:$PATH"
COPY app ./app

RUN useradd -r -u 1001 appuser && chown -R appuser /app
USER appuser

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/livez')"

CMD ["uvicorn", "app.main:app", \
     "--host", "0.0.0.0", "--port", "8000", \
     "--workers", "4"]
```

---
layout: two-cols-header
class: denser
---

# A6 · Dockerfile — what we gain

::left::

**Multi-stage build:**

- Builder stage installs dependencies (with all build tools) into a **venv**
- Final stage copies **only the finished `/venv`** (incl. `bin/` scripts, via `PATH`): no gcc, no headers
- Typical saving: **~100 MB** smaller image

**Non-root user:**

- `USER appuser` prevents container escape with root rights
- Many registries (GCR, ECR) **flag** root images as a security warning
- Compatible with Kubernetes `runAsNonRoot: true`

> **Further hardening:** `apt-get install --no-install-recommends`, `.dockerignore` for `__pycache__`, `/tmp` as a `tmpfs` volume in Compose.

::right::

**Healthcheck:**

- Docker / Kubernetes use the exit status for liveness
- Lightweight: a single HTTP call to `/livez`, stdlib only (`urllib`), no extra dependency
- Choose intervals so a restart is detected quickly (30 s ok, 5 min too much)

**Explicit CMD as a JSON array:**

- No shell wrapping → signals (SIGTERM) go straight to Uvicorn
- Graceful shutdown works with K8s rolling deploys
- `uvicorn --workers N` instead of gunicorn + `UvicornWorker` (deprecated since uvicorn 0.30; alternative: the `uvicorn-worker` package)

---
class: dense
---

# A7 · pre-commit — catching errors before the push

Hooks that run **locally before every commit**:

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.17.6   # = ruff version from requirements.txt
    hooks:
      - id: ruff
      - id: ruff-format
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v5.0.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-merge-conflict
      - id: detect-private-key      # prevents secret leaks
```

> **Advantage:** errors don't end up in CI; they stay on the laptop. CI gets faster, PR reviews focus on substance.

---

# A7 · pre-commit — installation & workflow

**Setup** (once per project):

```bash
pip install pre-commit
pre-commit install           # installs .git/hooks/pre-commit
pre-commit run --all-files   # run all hooks on all files manually
pre-commit autoupdate        # after a config change: refresh hook versions
```

**Git flow with hooks enabled:**

1. `git commit -m "..."` → **hooks run automatically**
2. Ruff fixes the formatting → **the commit is aborted**, the fixes are unstaged in the working tree
3. `git add` + `git commit` again → green this time

**CI integration** (`.github/workflows/ci.yml`, **same Ruff version** as in `.pre-commit-config.yaml`):

```yaml
- uses: pre-commit/action@v3.0.1
```

---
layout: end
---

# Thank you — and good luck!

**You now have the tools for production-ready Python APIs.**

Questions? Feedback?

