# FastAPI tests — example project

A small Notes API with three test levels that you introduce layer by layer in the course.

> Course venv active; every `cd` starts from the course folder `flask-fastapi-en-<version>/`.

## Structure

```
app/
  models.py        # domain + DTOs (Pydantic)
  repositories.py  # Protocol + in-memory implementation
  services.py      # business logic (DomainError, NoteService)
  main.py          # FastAPI composition + /weather (httpx)
tests/
  conftest.py           # client fixture (fresh repo via dependency_overrides)
  test_service_unit.py  # unit tests without HTTP
  test_integration.py   # end to end through TestClient
  test_weather_mock.py  # respx mock for httpx
```

## Running the tests

```bash
cd 6-focus-on-testability-and-extensibility/02-examples/fastapi_tests
python -m pytest
```

A single level:

```bash
python -m pytest tests/test_service_unit.py     # fast, no HTTP
python -m pytest tests/test_integration.py      # HTTP layer
python -m pytest tests/test_weather_mock.py     # external API mocked
```

## Running the app

```bash
uvicorn app.main:app --reload --port 5501
curl -X POST http://127.0.0.1:5501/notes -H 'content-type: application/json' \
  -d '{"title":"demo","body":"body"}'
curl http://127.0.0.1:5501/notes
```

The upper limit for notes comes from the environment variable `MAX_NOTES`
(default 100,000), e.g. `MAX_NOTES=2 uvicorn app.main:app --port 5501`.

## Teaching points

- **Unit**: shows that `NoteService` can be tested without FastAPI. Plain Python classes.
- **Integration**: `TestClient` talks to the app in-process, no server needed.
- **Mock**: `respx` intercepts `httpx.AsyncClient` calls: deterministic, works offline.
  The tests are normal sync functions, so pytest-asyncio isn't needed.
- **Fixture**: the `client` fixture plugs in a fresh `InMemoryNoteRepository`
  per test via `dependency_overrides`. Override instead of singleton reset.
