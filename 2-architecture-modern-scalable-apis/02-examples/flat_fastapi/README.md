# Flat orders API — anti-pattern comparison

This example is **deliberately badly structured**. It offers exactly the
same API surface as [`../layered_fastapi/`](../layered_fastapi/), except
that everything lives in **one file**: HTTP parsing, validation,
business rules and persistence mixed together.

Use the two examples for a **side-by-side comparison** in your editor.

> Course venv active; every `cd` starts from the course folder `flask-fastapi-en-<version>/`.

## Running it

```bash
cd 2-architecture-modern-scalable-apis/02-examples/flat_fastapi
uvicorn app:app --reload --port 5101
```

```bash
curl -s -X POST http://127.0.0.1:5101/orders \
  -H 'content-type: application/json' \
  -d '{"sku":"A1","qty":2}'
# {"id":1,"sku":"A1","qty":2}

# Hand-written validation misses edge cases: in Python, bool is an int.
curl -s -X POST http://127.0.0.1:5101/orders \
  -H 'content-type: application/json' \
  -d '{"sku":"A1","qty":true}'
# {"id":2,"sku":"A1","qty":true}   ← accepted and stored as is
```

## The symptoms (matching the slide "Symptoms of decay")

| Symptom on the slide | Where in the code? |
|----------------------|-------------|
| **Validation in the handler** | `app.py:21-26` — manual `isinstance` checks instead of Pydantic |
| **Global mutable state** | `app.py:14-15` — `ORDERS` + `NEXT_ID` as module globals |
| **Mixed layers** | `app.py:18-32` — HTTP, validation, domain, persistence in one handler |
| **No domain errors** | `app.py:24, 26` — straight to 422 instead of `DomainError` → mapping in the router |
| **`payload: dict`** | `app.py:19` — no typed DTO, no OpenAPI schema |
| **Magic numbers** | `app.py:23, 25` — `1..32`, `1..1000` with no source |
| **Gaps in hand-written validation** | `app.py:25` — `isinstance(True, int)` is `True`, so `{"qty": true}` is stored as `true`. The DTO in `layered_fastapi` (`qty: int`) at least turns it into the number `1`; with `Field(strict=True)` Pydantic rejects the bool |

## What happens as it grows?

Imagine three new requirements come in:

1. *"The `sku` check should also allow hyphens."*
2. *"We need a Postgres DB instead of in-memory."*
3. *"Creating an order should send an email."*

In `flat_fastapi/`: each of these steps extends the same function and
makes it longer. In `layered_fastapi/`: validation moves into the DTO,
persistence into a new repository, the email into the service, and the
handler stays unchanged.

→ **That is the value of layers.** Not the number of files, but
*where a change lands*.

## Related

- [`../layered_fastapi/`](../layered_fastapi/) — the clean variant
- Slide "Symptoms of decay" in `01-slides/ch02_slides.md`
- Slide "Layered architecture" for the refactoring target
