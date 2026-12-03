"""Hello FastAPI: smoke test for the course setup.

If this endpoint is reachable, FastAPI + Uvicorn + Pydantic are running on your system.
"""
import sys

import fastapi
import pydantic
from fastapi import FastAPI

app = FastAPI(title="Hello FastAPI Starter")


@app.get("/")
def hello():
    return {
        "framework": "fastapi",
        "version": fastapi.__version__,
        "pydantic": pydantic.VERSION,
        "python": sys.version.split()[0],
        "message": "Hello from the FastAPI starter, your setup works.",
    }
