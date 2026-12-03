# Chapter 4 starter — FastAPI (core)

A copy of `02-examples/fastapi_todos/` with three pieces missing. The places are marked with
`# TODO Task N`; the tasks are in `../../ch04_exercise.md`.

> Course venv active; every `cd` starts from the course folder `flask-fastapi-en-<version>/`.

```bash
cd 4-practical-development-REST/03-exercises/starter/fastapi_todos
uvicorn app.main:app --reload --port 5331
```

Swagger UI: <http://127.0.0.1:5331/docs>

## Self-check

```bash
python -m pytest              # no running server needed; green = done
python -m pytest -k get       # task 2 only
python -m pytest -k test_q    # task 3 only
python -m pytest -k bulk      # task 4 only
```

At the start the tests for the tasks are red, on purpose. The three "base" tests are green already.

The data lives in `todos.db` in the app folder. Deleting it resets the app.
