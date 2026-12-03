"""FastAPI composition with a search endpoint + a mockable /weather.

Run (course venv active, from the course folder):
    cd 6-focus-on-testability-and-extensibility/04-solutions/ch06_solution
    uvicorn app.main:app --reload --port 5511
"""
import httpx
from fastapi import Depends, FastAPI, HTTPException

from .models import NoteIn, NoteOut
from .repositories import InMemoryNoteRepository, NoteRepository
from .services import DomainError, NoteNotFound, NoteService

_repo = InMemoryNoteRepository()


def get_repo() -> NoteRepository:
    return _repo


def get_service(repo: NoteRepository = Depends(get_repo)) -> NoteService:
    return NoteService(repo)


def create_app() -> FastAPI:
    app = FastAPI(title="Testable Notes API (Solution)", version="1.0.0")

    @app.post("/notes", response_model=NoteOut, status_code=201)
    def create_note(payload: NoteIn, svc: NoteService = Depends(get_service)):
        try:
            note = svc.create(payload)
        except DomainError as e:
            raise HTTPException(422, str(e)) from e
        return NoteOut(id=note.id, title=note.title, body=note.body)

    # The static route /notes/search is registered BEFORE the path parameter
    # route /notes/{note_id}. Otherwise {note_id} would catch the string
    # "search" and answer every search with a 422.
    @app.get("/notes/search", response_model=list[NoteOut])
    def search_notes(q: str, svc: NoteService = Depends(get_service)):
        try:
            notes = svc.search(q)
        except DomainError as e:
            raise HTTPException(422, str(e)) from e
        return [NoteOut(id=n.id, title=n.title, body=n.body) for n in notes]

    @app.get("/notes/{note_id}", response_model=NoteOut)
    def get_note(note_id: int, svc: NoteService = Depends(get_service)):
        try:
            n = svc.get(note_id)
        except NoteNotFound as e:
            raise HTTPException(404, str(e)) from e
        return NoteOut(id=n.id, title=n.title, body=n.body)

    @app.get("/notes", response_model=list[NoteOut])
    def list_notes(svc: NoteService = Depends(get_service)):
        return [NoteOut(id=n.id, title=n.title, body=n.body) for n in svc.list_all()]

    @app.get("/weather")
    async def weather(city: str = "zurich"):
        async with httpx.AsyncClient(timeout=3) as client:
            r = await client.get(f"https://wttr.in/{city}?format=%t")
        return {"city": city, "temp": r.text.strip()}

    return app


app = create_app()
