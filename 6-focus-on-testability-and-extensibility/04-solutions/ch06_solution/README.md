# Chapter 6 — Sample solution

> Course venv active; every `cd` starts from the course folder `flask-fastapi-en-<version>/`.

## What's implemented?

- `NoteService.search(query)` with a case-insensitive search in title and body
- `GET /notes/search?q=...` endpoint with 422 for an empty query
- A complete test pyramid:
  - `test_first_unit.py`: the first test from the theory part, filled in
  - `test_search_unit.py`: pure unit tests
  - `test_search_http.py`: end to end via `TestClient`
  - `test_weather.py`: external API call mocked with `respx`
  - `test_dependency_override.py`: repository replaced via DI

## Running the tests

```bash
cd 6-focus-on-testability-and-extensibility/04-solutions/ch06_solution
python -m pytest -v
```

## Discussion points for the course

- **Why unit *and* integration?** Unit tests give fast feedback on the
  logic; integration secures the HTTP contract (status codes, response shape).
- **Why not do everything via TestClient?** Every TestClient call builds a
  response: 100× faster than real HTTP, but 100× slower than a
  plain Python unit test. Tests stay quick because the logic tests bypass
  the HTTP layer.
- **respx vs. mocking httpx directly**: respx intercepts at the transport level,
  i.e. your production URL and your auth headers get tested too. A
  plain `unittest.mock.patch` on `httpx.AsyncClient.get` would
  accidentally abstract that away.
- **Dependency override** is the clean FastAPI way to use fakes:
  no monkey patches, no singleton swapping.

## Smoke test against the running app

```bash
uvicorn app.main:app --port 5511 &
curl -X POST http://127.0.0.1:5511/notes -H 'content-type: application/json' \
  -d '{"title":"demo","body":"body"}'
curl "http://127.0.0.1:5511/notes/search?q=demo"
kill %1                      # stop the app again
```

## Upper limit `MAX_NOTES`

`NoteService` rejects new notes with a 422 ("note limit reached") once a limit is reached.
The limit comes from the environment variable `MAX_NOTES`, default 100,000: high enough
that it never kicks in during the chapter 7 load test. To try it out:

```bash
MAX_NOTES=2 uvicorn app.main:app --port 5511
```

In a unit test you inject the limit directly: `NoteService(repo, max_notes=2)`.
The store lives in the process: with `--workers 4`, each worker has its own notes
and its own limit.
