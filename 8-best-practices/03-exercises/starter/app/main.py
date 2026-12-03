"""Notes API — skeleton for chapter 8.

Already there: v2 CRUD without auth, /livez, /readyz; settings (settings.py)
and the structlog configuration (logging_conf.py) are done and wired up.

During the slides:
- Your turn: your own log line in create_note (slide "Your turn: JSON log")
Core:
- Task 1: plug in the request ID middleware
- Task 2: /metrics route
- Task 3: /token + current_user dependency on POST/PATCH/DELETE
Stretch goals:
- A: CORSMiddleware
- B: CI workflow (no change here)
- C: /v1/notes with Deprecation/Sunset headers
"""
from fastapi import FastAPI, HTTPException, Response

from .logging_conf import configure_logging, log  # noqa: F401  — log for your own events
from .models import NoteIn, NoteOut, NotePatch
from .settings import Settings, get_settings  # noqa: F401  — Settings for task 3
from .store import store

# TODO Task 1: from .middleware import request_id_middleware
# TODO Task 2: from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
# TODO Task 3: from fastapi import Depends
# TODO Task 3: from fastapi.security import OAuth2PasswordRequestForm
# TODO Task 3: from .auth import authenticate, current_user, issue_token
# TODO Stretch A: from fastapi.middleware.cors import CORSMiddleware


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(title=settings.app_name, version="2.0.0")

    # TODO Stretch A: app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, ...)
    # TODO Task 1: app.middleware("http")(request_id_middleware)

    # TODO Task 3: @app.post("/token"), issue_token after a successful authenticate

    @app.get("/v2/notes", response_model=list[NoteOut])
    def list_notes():
        return store.list()

    @app.get("/v2/notes/{note_id}", response_model=NoteOut)
    def get_note(note_id: int):
        note = store.get(note_id)
        if not note:
            raise HTTPException(404, "not found")
        return note

    @app.post("/v2/notes", response_model=NoteOut, status_code=201)
    def create_note(payload: NoteIn):
        # TODO Task 3: user: str = Depends(current_user), owner instead of 'anonymous'
        note = store.add(payload.title, payload.body, owner="anonymous")
        # TODO Your turn (slide "Your turn: JSON log"): log.info("note_created", note_id=note.id)
        return note

    @app.patch("/v2/notes/{note_id}", response_model=NoteOut)
    def update_note(note_id: int, payload: NotePatch):
        # TODO Task 3: user: str = Depends(current_user)
        note = store.get(note_id)
        if not note:
            raise HTTPException(404, "not found")
        if payload.title is not None:
            note.title = payload.title
        if payload.body is not None:
            note.body = payload.body
        return note

    @app.delete("/v2/notes/{note_id}", status_code=204)
    def delete_note(note_id: int):
        # TODO Task 3: user: str = Depends(current_user)
        if not store.delete(note_id):
            raise HTTPException(404, "not found")
        return Response(status_code=204)

    # TODO Stretch C: @app.get("/v1/notes") with Deprecation/Sunset/Link headers

    @app.get("/livez")
    def livez():
        return {"ok": True}

    @app.get("/readyz")
    def readyz():
        return {"ok": True, "notes": len(store.list())}

    # TODO Task 2: @app.get("/metrics", include_in_schema=False) returns
    #   Response(generate_latest(), media_type=CONTENT_TYPE_LATEST).
    #   Deliberately not app.mount("/metrics", make_asgi_app()): the mount answers
    #   with 307 → /metrics/, and curl without -L then shows nothing.

    return app


app = create_app()
