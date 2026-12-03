# Chapter 4 starter — Flask (stretch)

A copy of `02-examples/flask_todos/` with the same three pieces missing as in the FastAPI
starter. The places are marked with `# TODO Task N`; the tasks are in `../../ch04_exercise.md`.
For everyone who has finished FastAPI.

> Course venv active; every `cd` starts from the course folder `flask-fastapi-en-<version>/`.

```bash
cd 4-practical-development-REST/03-exercises/starter/flask_todos
flask --app wsgi:app run --port 5330 --debug
```

## Self-check

```bash
python -m pytest              # no running server needed; green = done
python -m pytest -k get       # task 2 only
python -m pytest -k test_q    # task 3 only
python -m pytest -k bulk      # task 4 only
```

At the start the tests for the tasks are red, on purpose. The three "base" tests are green already.

The data lives in `instance/todos.db` in the app folder. Deleting it resets the app.
