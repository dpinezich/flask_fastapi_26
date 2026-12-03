# Chapter 5 — Sample solution

> Run all commands from the course folder `flask-fastapi-en-<version>/` with the course venv active
> (see `0-material/setup.md`). No separate venv, no `pip install`: everything is already installed.

```bash
cd 5-validation-serialisation-and-documentation/04-solutions/ch05_solution
uvicorn app:app --reload --port 5411
```

Open `http://127.0.0.1:5411/docs` in the browser. Port 5411 rather than 5410, so your starter can keep running alongside it.

The same tests as in the starter, all green here: `pytest -q` in this folder.

## What got better?

| Before | After |
|-----|------|
| `email: str` | `email: EmailStr` |
| `username: str` | pattern, min/max length, lowercase normalisation |
| `website: str` | `HttpUrl \| None` |
| `age: int` (input) | no longer an input — computed from `birthday` via `@computed_field` |
| `birthday: date` | `@field_validator("birthday")`: `<= today` |
| OpenAPI = default | tags, summaries, descriptions, examples |
| `extra` lax | `extra="forbid"` on `UserIn` |

> **Why `mode="before"` on the username validator?** The default (`mode="after"`)
> would only run **after** the pattern check `^[a-z0-9_-]+$`, so uppercase letters would be
> rejected before `.lower()` ever runs. `mode="before"` runs on the raw input,
> so also **before** `str_strip_whitespace`, which is why the validator strips by itself.

> **Why `field_validator` rather than `model_validator` for `birthday`?** The rule concerns
> a single field. A `field_validator` attaches the error to that field (`"loc": ["body", "birthday"]`),
> so a frontend can show it right next to the input. A `model_validator` only reports
> `["body"]`; it is meant for rules across several fields (e.g. `check_out > check_in`).

## Error examples

```bash
# invalid email
curl -X POST http://127.0.0.1:5411/users \
  -H 'content-type: application/json' \
  -d '{"username": "x", "email": "bad", "birthday": "2020-01-01"}'
# 422 — username too short, email invalid

# future birthday
curl -X POST http://127.0.0.1:5411/users \
  -H 'content-type: application/json' \
  -d '{"username": "ada", "email": "ada@example.com", "birthday": "2099-01-01"}'
# 422 — loc ["body", "birthday"]: birthday must not be in the future

# age is no longer accepted (extra="forbid" + computed field)
curl -X POST http://127.0.0.1:5411/users \
  -H 'content-type: application/json' \
  -d '{"username": "ada", "email": "ada@example.com", "age": 36, "birthday": "1990-04-01"}'
# 422 — extra inputs are not permitted
```
