"""Composition root: wires the layers together and creates the FastAPI app."""
from fastapi import FastAPI

from .routers import router as notes_router


def create_app() -> FastAPI:
    app = FastAPI(title="Layered Notes API", version="1.0.0")
    app.include_router(notes_router)
    return app


app = create_app()
