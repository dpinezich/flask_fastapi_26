# Starter — Chapter 8

Skeleton for the production exercise. The boilerplate (store, models, settings,
logging configuration, tests) is done; you only add the cross-cutting concerns.
The tasks are in `../ch08_exercise.md`.

## Setup

In the course folder `flask-fastapi-en-<version>/` with the course venv active (the
packages are already installed, no separate venv needed):

```bash
cd 8-best-practices/03-exercises/starter
cp .env.example .env
```

`.env.example`, `.env`, `.gitignore` and `.github/` start with a dot, so they are
hidden: use `ls -a` in the terminal, Cmd+Shift+. in the Finder, or
"View → Hidden items" in Windows Explorer.

## What to do

The files contain `# TODO` markers per task:

| Task | File(s) |
|---------|-----------|
| 1 — Request ID middleware | `app/middleware.py`, `app/main.py` |
| 2 — `/metrics` | `app/metrics.py`, `app/middleware.py`, `app/main.py` |
| 3 — JWT auth | `app/auth.py`, `app/main.py` |
| Stretch goal A — CORS | `app/main.py` |
| Stretch goal B — CI | `.github/workflows/ci.yml` (create it) |
| Stretch goal C — versioning | `app/main.py` (`/v1/notes`) |

Done and only for reading: `app/settings.py` (12-factor settings, `SECRET_KEY`
without a default) and `app/logging_conf.py` (structlog with JSON output).

## Running the tests

```bash
pytest -q
```

The tests in `tests/test_auth.py` are the acceptance criteria for tasks 1–3.
All green → core done. The tests for stretch goals A and C are commented out.

## Starting the server

```bash
uvicorn app.main:app --reload --port 5701
```

Then: http://127.0.0.1:5701/docs
