"""Composition root: builds the FastAPI app and mounts the routers."""
from fastapi import FastAPI

from .routers import router as orders_router


def create_app() -> FastAPI:
    app = FastAPI(title="Layered Orders API", version="1.0.0")
    app.include_router(orders_router)
    return app


app = create_app()
