# FastAPI Todos API

Complete CRUD example with SQLAlchemy 2.0, Pydantic and a clean separation between service and router.

> Course venv active; every `cd` starts from the course folder `flask-fastapi-en-<version>/`.

## Getting started

```bash
cd 4-practical-development-REST/02-examples/fastapi_todos
uvicorn app.main:app --reload --port 5301
```

Swagger UI in the browser: <http://127.0.0.1:5301/docs>

## Try it out

```bash
# create (due_at needs a time zone; UTC is stored)
curl -X POST http://127.0.0.1:5301/todos \
  -H 'content-type: application/json' \
  -d '{"title": "Buy groceries", "priority": 2, "due_at": "2026-11-20T09:00:00+01:00"}'

# list + filter
curl 'http://127.0.0.1:5301/todos?priority=2'

# fetch one
curl http://127.0.0.1:5301/todos/1

# partial update
curl -X PATCH http://127.0.0.1:5301/todos/1 \
  -H 'content-type: application/json' \
  -d '{"done": true}'

# delete
curl -X DELETE http://127.0.0.1:5301/todos/1
```

The data lives in `todos.db` in the app folder. Deleting it resets the demo.

## Time zones

SQLite does not store a time zone. So that `+01:00` isn't silently lost, the schema requires
a time zone (`AwareDatetime`, none → 422) and converts to UTC; the column type `UTCDateTime`
in `app/models.py` returns tz-aware UTC again when reading.

## Production

```bash
# Recommended: uvicorn directly with several workers
uvicorn app.main:app --workers 4 --host 0.0.0.0 --port 5301
```

If you want gunicorn in front as a process manager, use the worker class from the package
[`uvicorn-worker`](https://github.com/Kludex/uvicorn-worker) (already installed in the course venv;
the old class `uvicorn.workers.UvicornWorker` is deprecated). gunicorn does not run on Windows.

```bash
gunicorn app.main:app -w 4 \
  -k uvicorn_worker.UvicornWorker \
  -b 0.0.0.0:5301
```
