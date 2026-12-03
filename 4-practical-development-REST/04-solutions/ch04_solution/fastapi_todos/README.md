# fastapi_todos — Sample solution

The starter `03-exercises/starter/fastapi_todos/` with its TODOs filled in: `GET /todos/{todo_id}`
(task 2), the search filter `?q=` (task 3), `POST /todos/bulk-done` (task 4), plus the stretch
goal keyset pagination (`?after_id=&limit=`). `../README.md` explains the changes.

> Course venv active; every `cd` starts from the course folder `flask-fastapi-en-<version>/`.

```bash
cd 4-practical-development-REST/04-solutions/ch04_solution/fastapi_todos
uvicorn app.main:app --reload --port 5321
python -m pytest                                   # no running server needed
```

```bash
curl 'http://127.0.0.1:5321/todos?q=milk&done=false'
curl 'http://127.0.0.1:5321/todos?limit=2&after_id=0'
curl -X POST http://127.0.0.1:5321/todos/bulk-done \
  -H 'content-type: application/json' -d '{"ids": [1, 2]}'
```

Filled in compared with the starter:

| File | Change |
|---|---|
| `app/routers/todos.py` | route `GET /todos/{todo_id}`; query parameters `q`, `after_id`, `limit`; route `POST /todos/bulk-done` |
| `app/services/todo_service.py` | `list_todos()` with `q`, `after_id`, `limit`; new method `bulk_done()` |
| `app/schemas.py` | `BulkDoneIn`, `BulkDoneOut` |
| `test_todos.py` | the same self-check as in the starter, green here |
| `test_stretch.py` | only here: keyset pagination |
