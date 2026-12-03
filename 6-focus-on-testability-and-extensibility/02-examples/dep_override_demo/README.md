# Dependency override demo

Focused example for **`app.dependency_overrides`**, the FastAPI killer feature
for testability that the slides put front and centre.

Complements [`../fastapi_tests/`](../fastapi_tests/) (the test pyramid as a whole):
here we only show the override mechanism, but **across three dimensions**:

| Override | What gets replaced? | Why? |
|----------|-------------------|--------|
| `get_email_sender` | external SMTP sender → `FakeEmailSender` | no network in tests |
| `get_settings` | prod settings → `Settings(...)` with test values | deterministic behaviour, no `.env` needed |
| Mutating the test settings | feature flag off | shows: same client, different run, no new fixture |

> Course venv active; every `cd` starts from the course folder `flask-fastapi-en-<version>/`.

## Running it

```bash
cd 6-focus-on-testability-and-extensibility/02-examples/dep_override_demo
python -m pytest
```

Optionally start the app itself. Without an override, sending the mail fails
on purpose (500); that is exactly what the tests replace:

```bash
uvicorn app.main:app --reload --port 5502
curl -X POST "http://127.0.0.1:5502/users?email=ada@example.com"
```

## What you see in the tests

- **`conftest.py`**: three fixtures (`fake_sender`, `test_settings`, `client`)
  that together give you a **fully isolated** app setup.
- **`test_overrides.py:4`**: override 1, external service.
- **`test_overrides.py:18`**: override 2, feature flag mutated inside the test
  without rebuilding the client.
- **`test_overrides.py:29`**: override 3, the override bypasses the `lru_cache`
  of `get_settings`. An important trap that is often overlooked
  in production code.

## Cleanup rule

Every fixture that sets overrides **must** remove them again at the end:

```python
yield c
app.dependency_overrides.clear()
```

Without `clear()`, overrides leak between tests, which is especially nasty with
`scope="module"` or `scope="session"`.

## Related

- [`../fastapi_tests/`](../fastapi_tests/): the complete test pyramid
- Slide "Dependency override — full example" in `01-slides/ch06_slides.md`
