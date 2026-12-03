# Flask Todos API

Complete CRUD example with SQLAlchemy, Pydantic schemas and a clean separation between service and blueprint.

> Course venv active; every `cd` starts from the course folder `flask-fastapi-en-<version>/`.

## Getting started

```bash
cd 4-practical-development-REST/02-examples/flask_todos
flask --app wsgi:app run --port 5300 --debug
```

## Try it out

Every response carries `X-Request-ID` and `X-Response-Time` (request hooks in `app/__init__.py`), visible with `curl -i`.

```bash
# create (due_at needs a time zone; UTC is stored)
curl -X POST http://127.0.0.1:5300/todos \
  -H 'content-type: application/json' \
  -d '{"title": "Buy groceries", "priority": 2, "due_at": "2026-11-20T09:00:00+01:00"}'

# list + filter
curl 'http://127.0.0.1:5300/todos?priority=2'

# fetch one
curl -i http://127.0.0.1:5300/todos/1

# partial update
curl -X PATCH http://127.0.0.1:5300/todos/1 \
  -H 'content-type: application/json' \
  -d '{"done": true}'

# delete
curl -X DELETE http://127.0.0.1:5300/todos/1
```

The data lives in `instance/todos.db` in the app folder. Deleting it resets the demo.

## Time zones

SQLite does not store a time zone. So that `+01:00` isn't silently lost, the schema requires
a time zone (`AwareDatetime`, none → 422) and converts to UTC; the column type `UTCDateTime`
in `app/models.py` returns tz-aware UTC again when reading.

## Production

```bash
# macOS / Linux
gunicorn -w 4 --threads 4 -b 0.0.0.0:5300 wsgi:app
```

gunicorn does not run on Windows. For the course, use `flask run` there (as above); a
production-ready WSGI server for Windows is [waitress](https://docs.pylonsproject.org/projects/waitress/)
(`waitress-serve --port=5300 wsgi:app`, not in the course venv).
