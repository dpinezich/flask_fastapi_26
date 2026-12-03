# Starter — chapter 5

A minimal Users API with very lax validation. The tasks are in `../ch05_exercise.md`.

> Run all commands from the course folder `flask-fastapi-en-<version>/` with the course venv active
> (see `0-material/setup.md`). No separate venv, no `pip install`: everything is already installed.

```bash
cd 5-validation-serialisation-and-documentation/03-exercises/starter
uvicorn app:app --reload --port 5410
```

Swagger UI: `http://127.0.0.1:5410/docs`. **Take the screenshot first (task 0)**, then change `app.py`;
`--reload` restarts the app every time you save.

Quick check without a browser:

```bash
curl -X POST http://127.0.0.1:5410/users \
  -H 'content-type: application/json' \
  -d '{"username": "  Ada L!", "email": "bad", "age": -3, "birthday": "2099-01-01"}'
# Starter: 201 Created. After your changes: 422 with one error per field.
```

Self-check after each task, in the same folder in a second terminal:

```bash
pytest -q        # starter: 13 red. All green = done.
```
