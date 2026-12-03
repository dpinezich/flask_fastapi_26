"""Sample solution for the chapter 1 exercise, FastAPI: the starter with the TODOs filled in."""
import os

from fastapi import FastAPI

# Task 2: constants, optionally from environment variables (a preview of 12-factor in chapter 8)
APP_NAME = os.getenv("APP_NAME", "hello-fastapi")
APP_VERSION = os.getenv("APP_VERSION", "0.1.0")

app = FastAPI(title="Hello FastAPI", version="0.1.0")


@app.get("/hello")
async def hello() -> dict[str, str]:
    return {"message": "Hello, FastAPI!"}


@app.get("/items/{item_id}")
async def read_item(item_id: int) -> dict[str, int]:
    """Shows type validation: /items/abc returns 422 automatically."""
    return {"id": item_id}


# Task 1
@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


# Task 2
@app.get("/version")
async def version() -> dict[str, str]:
    return {"app": APP_NAME, "version": APP_VERSION}
