"""Composition root for FastAPI Todos."""
from fastapi import FastAPI

from .db import Base, engine
from .routers import todos


def create_app() -> FastAPI:
    app = FastAPI(title="FastAPI Todos", version="1.0.0")
    Base.metadata.create_all(bind=engine)  # demo only — in production: Alembic
    app.include_router(todos.router, prefix="/todos", tags=["todos"])
    return app


app = create_app()
