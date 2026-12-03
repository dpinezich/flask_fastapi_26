# Pydantic v2 deep dive

A walk through the Pydantic features you need in every FastAPI project.

> Run all commands from the course folder `flask-fastapi-en-<version>/` with the course venv active
> (see `0-material/setup.md`). No separate venv, no `pip install`: everything is already installed.

```bash
cd 5-validation-serialisation-and-documentation/02-examples/pydantic_deepdive
python demo.py
```

> `EmailStr` needs the `email-validator` package (extra `pydantic[email]`); it is listed in the
> course `requirements.txt` and already installed in the course venv.

Covered:
- `Field()` constraints (min/max length, ge/le, patterns)
- Special types: `EmailStr`, `HttpUrl`, `SecretStr`
- `ConfigDict`: `extra="forbid"`, `frozen`, `str_strip_whitespace`
- `@field_validator` for single-field rules (error `loc` = field name) and `@model_validator`
  for cross-field rules (empty error `loc`: the error belongs to the whole model)
- `model_dump_json()` and `model_validate()` with ORM-like objects
