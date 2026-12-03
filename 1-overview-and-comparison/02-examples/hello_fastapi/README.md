# Hello FastAPI

Minimal FastAPI example for the opening demo.

> Course venv active; every `cd` starts from the course folder `flask-fastapi-en-<version>/`.

## Run

```bash
cd 1-overview-and-comparison/02-examples/hello_fastapi
uvicorn app:app --reload --port 5002
```

## Test

```bash
curl http://127.0.0.1:5002/hello
# {"message":"Hello, FastAPI!"}

# Type validation in action:
curl http://127.0.0.1:5002/items/42
# {"id":42}
curl http://127.0.0.1:5002/items/abc
# 422: FastAPI validates the path parameter automatically

# Swagger UI in the browser: http://127.0.0.1:5002/docs
```
