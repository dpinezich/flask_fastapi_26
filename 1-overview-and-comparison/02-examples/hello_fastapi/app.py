"""Minimal FastAPI example: "Hello API"."""
from fastapi import FastAPI
import re

app = FastAPI(title="Hello FastAPI", version="0.1.0")


@app.get("/hello")
async def hello() -> dict[str, str]:
    return {"message": "Hello, FastAPI!"}


@app.get("/items/{item_id}")
async def read_item(item_id: int) -> dict[str, int]:
    """Shows type validation: /items/abc returns 422 automatically."""
    return {"id": item_id}
