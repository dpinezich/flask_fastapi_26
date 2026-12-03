# flask_todos — Sample solution

The starter `03-exercises/starter/flask_todos/` with its TODOs filled in: `GET /todos/<todo_id>`
(task 2), the search filter `?q=` (task 3), `POST /todos/bulk-done` (task 4), plus the stretch
goal keyset pagination (`?after_id=&limit=`). `../README.md` explains the changes.

> Course venv active; every `cd` starts from the course folder `flask-fastapi-en-<version>/`.

```bash
cd 4-practical-development-REST/04-solutions/ch04_solution/flask_todos
flask --app wsgi:app run --port 5320 --debug
python -m pytest                                   # no running server needed
```

```bash
curl 'http://127.0.0.1:5320/todos?q=milk&done=false'
curl 'http://127.0.0.1:5320/todos?limit=2&after_id=0'
curl -X POST http://127.0.0.1:5320/todos/bulk-done \
  -H 'content-type: application/json' -d '{"ids": [1, 2]}'
```

Filled in compared with the starter:

| File | Change |
|---|---|
| `app/blueprints/todos.py` | route `GET /todos/<todo_id>`; query parameters `q`, `after_id`, `limit`; route `POST /todos/bulk-done` |
| `app/services.py` | `list_todos()` with `q`, `after_id`, `limit`; new method `bulk_done()` |
| `app/schemas.py` | `BulkDoneIn` |
| `test_todos.py` | the same self-check as in the starter, green here (in-memory DB via `create_app(config)`) |
| `test_stretch.py` | only here: keyset pagination |
