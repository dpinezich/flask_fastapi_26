# Chapter 8 — Sample solution: production-ready Notes API

Run every command in the course folder `flask-fastapi-en-<version>/` with the course venv
active (the packages are already installed):

```bash
cd 8-best-practices/04-solutions/ch08_solution
```

Shows all the production features together:

| Feature | File |
|---------|-------|
| Structured logging (JSON) | `app/logging_conf.py` |
| Request ID middleware | `app/middleware.py` |
| Prometheus metrics | `app/metrics.py` + `/metrics` route in `app/main.py` |
| JWT auth (OAuth2 password) | `app/auth.py` |
| 12-factor settings | `app/settings.py` + `.env.example` |
| CORS | `CORSMiddleware` in `app/main.py` |
| URL versioning + deprecation | `/v1/notes` vs. `/v2/notes` |
| Health endpoints | `/livez` + `/readyz` |
| CI pipeline | `.github/workflows/ci.yml` |
| Tests | `tests/test_auth.py` |

`.env.example` and `.github/` start with a dot, so they are hidden: use `ls -a`
in the terminal, Cmd+Shift+. in the Finder, or "View → Hidden items" in
Windows Explorer.

## Running it

```bash
cp .env.example .env
uvicorn app.main:app --reload --port 5700
```

> `SECRET_KEY` deliberately has **no default**: without `.env` (or an environment
> variable) the app does not start (12-factor). In the tests, `tests/conftest.py`
> sets the secret as an environment variable.

Swagger UI: http://127.0.0.1:5700/docs

## Smoke test

In a second terminal (same folder):

```bash
# Token
TOKEN=$(curl -s -X POST 127.0.0.1:5700/token \
  -d 'username=alice&password=wonderland' | jq -r .access_token)

# Create (with token)
curl -s -X POST 127.0.0.1:5700/v2/notes \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"prod","body":"ready"}' | jq

# Partial update (with token)
curl -s -X PATCH 127.0.0.1:5700/v2/notes/1 \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"updated"}' | jq

# Public list
curl -s 127.0.0.1:5700/v2/notes | jq

# Metrics
curl -s 127.0.0.1:5700/metrics | grep http_requests_total

# Legacy v1 (with deprecation)
curl -i 127.0.0.1:5700/v1/notes
```

Without `jq`: use `| python3 -m json.tool` instead of `| jq`, and extract the token with
`python3 -c "import sys, json; print(json.load(sys.stdin)['access_token'])"`.

## Tests and lint

```bash
pytest -q
ruff check .
mypy app
```

## Teaching notes

- `current_user` is injected via `Depends`, so it is trivial to swap out in tests
- `USERS` in the source code is only for the demo; in production it comes from a database
- `HS256` for an easy start; production uses RS256 with key rotation
- `structlog.contextvars` is asyncio-safe and isolated per request
- `/metrics` is a normal route, not a mount: `app.mount("/metrics", …)` answers
  with a 307 to `/metrics/`, and `curl` without `-L` then shows nothing
