# Layered FastAPI — example

A complete mini API with clear layering.

```
app/
├── models.py        # Domain + DTOs
├── repositories.py  # In-memory storage (swappable)
├── services.py      # Business logic
├── routers.py       # HTTP endpoints (thin)
└── main.py          # Composition root
```

> Course venv active; every `cd` starts from the course folder `flask-fastapi-en-<version>/`.

## Running it

```bash
cd 2-architecture-modern-scalable-apis/02-examples/layered_fastapi
uvicorn app.main:app --reload --port 5100
```

Swagger UI in the browser: http://127.0.0.1:5100/docs

## Quick tests

```bash
curl -X POST http://127.0.0.1:5100/orders -H 'content-type: application/json' \
  -d '{"sku": "A1", "qty": 3}'
# {"id":1,"sku":"A1","qty":3}

curl http://127.0.0.1:5100/orders/1
# {"id":1,"sku":"A1","qty":3}
```
