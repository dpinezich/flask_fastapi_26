# FastAPI docs — customised

Example API with rich OpenAPI metadata: tags, summaries, descriptions, multiple examples.

> Run all commands from the course folder `flask-fastapi-en-<version>/` with the course venv active
> (see `0-material/setup.md`). No separate venv, no `pip install`: everything is already installed.

```bash
cd 5-validation-serialisation-and-documentation/02-examples/fastapi_docs_custom
uvicorn app:app --reload --port 5401
```

Open in the browser:
- `http://127.0.0.1:5401/docs` — Swagger UI
- `http://127.0.0.1:5401/redoc` — ReDoc
- `http://127.0.0.1:5401/openapi.json` — raw spec

Compare the generated UI with a minimal app: a world of difference.

> **Multi-line descriptions:** `description="""…"""` inside indented code carries the indentation along.
> Markdown turns 4+ spaces into a code block, which is why the text is wrapped in `inspect.cleandoc(...)`.
