"""Starter for the chapter 1 exercise, FastAPI. A copy of the demo; the gaps are marked TODO."""
import os

from fastapi import FastAPI

# TODO task 2: define the constants APP_NAME ("hello-fastapi") and APP_VERSION ("0.1.0").

app = FastAPI(title="Hello FastAPI", version="0.1.0")


@app.get("/hello")
async def hello() -> dict[str, str]:
    return {"message": "Hello, FastAPI!"}


@app.get("/items/{item_id}")
async def read_item(item_id: int) -> dict[str, int]:
    """Shows type validation: /items/abc returns 422 automatically."""
    return {"id": item_id}


# TODO task 1: GET /healthz returns {"status": "ok"} with status code 200.


# TODO task 2: GET /version returns {"app": APP_NAME, "version": APP_VERSION}.
