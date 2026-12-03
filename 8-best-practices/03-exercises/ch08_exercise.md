# Exercise — Chapter 8: Production-ready API

**Duration:** about 22 minutes (core tasks 1–3)

## Goal

You make the Notes API production-ready: request ID in the log, metrics, JWT auth.
CORS, CI and versioning are stretch goals.

It is the same Notes API as in chapters 2, 6 and 7 (step 4 of the common thread), here
with `/v2` routes and ready-made boilerplate. Work in the starter; the tests check
exactly this structure. If you want to make your own copy from chapter 7
production-ready, transfer the patterns there afterwards.

## Starting point

The `starter/` folder contains the Notes API with store, models, settings
(`app/settings.py`), logging configuration (`app/logging_conf.py`) and tests.
The endpoints live under `/v2/notes`. You only add the cross-cutting concerns:
every task has `# TODO` markers in the right places, and the tests in
`tests/test_auth.py` are your acceptance criteria.

If you already joined in during the slides (slide "Your turn: JSON log"), `.env` and
the server are already there and you can skip this section.

In the course folder `flask-fastapi-en-<version>/` with the course venv active (the packages are already installed):

```bash
cd 8-best-practices/03-exercises/starter
cp .env.example .env
pytest -q   # shows you which tests are still red
```

`.env.example` is a hidden file (it starts with a dot): use `ls -a` in the terminal,
Cmd+Shift+. in the Finder, or "View → Hidden items" in Windows Explorer.

Server for the `curl` checks (second terminal, same folder):

```bash
uvicorn app.main:app --reload --port 5701
```

## Task 1 — Request ID middleware (`app/middleware.py`, `app/main.py`)

- read `X-Request-ID` from the header or create one with `uuid4()`
- bind it into the log context with `structlog.contextvars.bind_contextvars(...)`
- log one `request_done` line per request with status and duration
- return the ID in the response header, call `clear_contextvars()` in the `finally`
- plug it in in `main.py`: `app.middleware("http")(request_id_middleware)`

**Done when:** `curl -i -H "X-Request-ID: abc123" 127.0.0.1:5701/v2/notes`
shows the header `x-request-id: abc123` and `abc123` appears in the log line.

<details>
<summary>💡 Tip 1</summary>

The skeleton is in the docstring of `app/middleware.py`; the slide "Request ID: tying
log lines together" shows the core. Measure the duration with `time.perf_counter()` before and after
`call_next`, i.e. in the `finally`.

</details>

<details>
<summary>💡 Tip 2</summary>

```python
async def request_id_middleware(request, call_next):
    rid = request.headers.get("X-Request-ID") or str(uuid4())
    structlog.contextvars.bind_contextvars(
        request_id=rid, path=request.url.path, method=request.method
    )
    start = time.perf_counter()
    response = None
    try:
        response = await call_next(request)
        return response
    finally:
        elapsed = time.perf_counter() - start
        status_code = response.status_code if response is not None else 500
        log.info("request_done", status=status_code, duration_ms=round(elapsed * 1000, 2))
        if response is not None:
            response.headers["X-Request-ID"] = rid
        structlog.contextvars.clear_contextvars()
```

</details>

## Task 2 — `/metrics` (`app/metrics.py`, `app/middleware.py`, `app/main.py`)

- define `Counter http_requests_total{method,path,status}` and
  `Histogram http_request_duration_seconds{path}`
- fill them in the middleware, label = route template (`/v2/notes/{note_id}`)
- expose them as a route in `main.py`:
  `Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)`

**Done when:** `curl -s 127.0.0.1:5701/metrics | grep http_requests_total`
returns lines after a few requests.

<details>
<summary>💡 Tip 1</summary>

A counter only goes up (number of requests); a histogram sorts measurements into
buckets (duration). Both get a name, a description and a list of label names. You fill
them in the middleware, in the same `finally` as the log line.

</details>

<details>
<summary>💡 Tip 2</summary>

```python
# app/metrics.py
REQUESTS = Counter("http_requests_total", "Total HTTP requests", ["method", "path", "status"])
DURATION = Histogram("http_request_duration_seconds", "Request duration in seconds", ["path"])

# app/middleware.py, in the finally
route = request.scope.get("route")
path_label = route.path_format if route else "unmatched"
DURATION.labels(path_label).observe(elapsed)
REQUESTS.labels(request.method, path_label, status_code).inc()
```

</details>

## Task 3 — JWT auth (`app/auth.py`, `app/main.py`)

- fill in `authenticate`, `issue_token` (15 min TTL from the settings) and `current_user`;
  always send 401 with `WWW-Authenticate: Bearer`
- `POST /token` with `OAuth2PasswordRequestForm`
- `POST`, `PATCH` and `DELETE` on `/v2/notes` need `Depends(current_user)`
- `GET /v2/notes` stays public

**Done when:** `pytest -q` is green (POST without a token → 401, with a token → 201).

<details>
<summary>💡 Tip 1</summary>

Order: first `authenticate` (dict lookup + `bcrypt.checkpw`), then `issue_token`
(slide "Issuing a JWT correctly", without `iss`/`aud`), then `current_user` (slide
"FastAPI + JWT"). Only then `/token` and the `Depends` in `main.py`. You can also try it
out in Swagger UI at `/docs` with the "Authorize" button (alice / wonderland).

</details>

<details>
<summary>💡 Tip 2</summary>

```python
# app/main.py, inside create_app()
@app.post("/token")
def token(form: OAuth2PasswordRequestForm = Depends(),
          settings: Settings = Depends(get_settings)):
    user = authenticate(form.username, form.password)
    if not user:
        raise HTTPException(401, "bad credentials",
                            headers={"WWW-Authenticate": "Bearer"})
    return {"access_token": issue_token(user["username"], settings),
            "token_type": "bearer"}

@app.post("/v2/notes", response_model=NoteOut, status_code=201)
def create_note(payload: NoteIn, user: str = Depends(current_user)):
    ...
```

`current_user` first catches `jwt.ExpiredSignatureError`, then `jwt.PyJWTError`, and
raises `HTTPException(401, …, headers={"WWW-Authenticate": "Bearer"})` in each case.

</details>

## Stretch goals

For those who finish early; the sample solution contains all three.

### Stretch goal A — CORS

- `CORSMiddleware` with `allow_origins=settings.cors_origins`
  (in `.env`: `["http://localhost:3000"]`), methods `GET, POST, PATCH, DELETE`,
  headers `Authorization, Content-Type`, `allow_credentials=True`
- enable the commented-out test `test_cors_preflight_allows_frontend`

### Stretch goal B — CI workflow

- create `.github/workflows/ci.yml`: checkout → setup-python → `pip install -r requirements.txt`
  → `ruff check .` → `pytest -q`, matrix Python 3.11 to 3.14
- Check locally: run the same commands in the starter folder
- On GitHub: push the starter folder as a repository of its own (`git init`, `git add .`,
  `git commit`, `git push`); GitHub only finds workflows under `.github/workflows/`
  at the root of the repository. Green on a pull request = done.

### Stretch goal C — versioning

- `GET /v1/notes` returns the old shape `{"id": …, "text": "title: body"}`
- with the headers `Deprecation: @1798761600`, `Sunset: Thu, 01 Jul 2027 00:00:00 GMT`
  and `Link: </v2/notes>; rel="successor-version"`
- enable the commented-out test `test_v1_has_deprecation_header`
