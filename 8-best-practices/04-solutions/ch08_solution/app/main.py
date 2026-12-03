"""Production-ready Notes API — chapter 8 sample solution."""
from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from .auth import authenticate, current_user, issue_token
from .logging_conf import configure_logging, log
from .middleware import request_id_middleware
from .models import NoteIn, NoteOut, NotePatch
from .settings import Settings, get_settings
from .store import store


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(title=settings.app_name, version="2.0.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )
    app.middleware("http")(request_id_middleware)

    # --- auth ------------------------------------------------------------
    @app.post("/token")
    def token(
        form: OAuth2PasswordRequestForm = Depends(),
        settings: Settings = Depends(get_settings),
    ):
        user = authenticate(form.username, form.password)
        if not user:
            log.warning("login_failed", username=form.username)
            raise HTTPException(
                401, "bad credentials",
                headers={"WWW-Authenticate": "Bearer"},  # RFC 6750
            )
        log.info("login_ok", username=user["username"])
        return {
            "access_token": issue_token(user["username"], settings),
            "token_type": "bearer",
        }

    # --- v2 notes (current) ----------------------------------------------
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
    def create_note(payload: NoteIn, user: str = Depends(current_user)):
        note = store.add(payload.title, payload.body, owner=user)
        log.info("note_created", note_id=note.id, owner=user)
        return note

    @app.patch("/v2/notes/{note_id}", response_model=NoteOut)
    def update_note(
        note_id: int, payload: NotePatch, user: str = Depends(current_user)
    ):
        note = store.get(note_id)
        if not note:
            raise HTTPException(404, "not found")
        if payload.title is not None:
            note.title = payload.title
        if payload.body is not None:
            note.body = payload.body
        log.info("note_updated", note_id=note_id, by=user)
        return note

    @app.delete("/v2/notes/{note_id}", status_code=204)
    def delete_note(note_id: int, user: str = Depends(current_user)):
        if not store.delete(note_id):
            raise HTTPException(404, "not found")
        log.info("note_deleted", note_id=note_id, by=user)
        return Response(status_code=204)

    # --- v1 legacy (deprecated) ------------------------------------------
    @app.get("/v1/notes")
    def list_notes_v1(response: Response):
        # RFC 9745: Structured Field Date = @ + Unix timestamp (1 Jan 2027)
        response.headers["Deprecation"] = "@1798761600"
        # RFC 8594: classic HTTP date (1 Jul 2027 is a Thursday)
        response.headers["Sunset"] = "Thu, 01 Jul 2027 00:00:00 GMT"
        response.headers["Link"] = '</v2/notes>; rel="successor-version"'
        return [{"id": n.id, "text": f"{n.title}: {n.body}"} for n in store.list()]

    # --- health ----------------------------------------------------------
    @app.get("/livez")
    def livez():
        return {"ok": True}

    @app.get("/readyz")
    def readyz():
        return {"ok": True, "notes": len(store.list())}

    # --- metrics -------------------------------------------------------
    # A route, not app.mount("/metrics", make_asgi_app()): a mount answers
    # /metrics with 307 → /metrics/, so curl without -L sees nothing.
    @app.get("/metrics", include_in_schema=False)
    def metrics() -> Response:
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    return app


app = create_app()
