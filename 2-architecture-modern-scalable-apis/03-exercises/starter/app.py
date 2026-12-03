"""Flat FastAPI demo: to be refactored into layers.

Everything lives in a single file:
    - HTTP handling
    - Business rules
    - In-memory storage
Task 1: mark the layers (# R / # S / # Repo after the lines).
Task 2 (see the exercise): split it into models / repositories / services / routers.
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="Flat Notes API", version="0.0.1")


class NoteIn(BaseModel):
    title: str = Field(min_length=1, max_length=80)
    body: str = Field(max_length=10_000)


class NoteOut(BaseModel):
    id: int
    title: str
    body: str


# ── Storage (module global) ─────────────────────────────────────────────
_notes: dict[int, dict] = {}
_next_id = 1


@app.post("/notes", response_model=NoteOut, status_code=201)
def create_note(note: NoteIn):
    global _next_id
    # Business rule: the title must not consist of whitespace only
    if not note.title.strip():
        raise HTTPException(status_code=422, detail="title cannot be empty")
    # Business rule: max. 100 notes (demo limit)
    if len(_notes) >= 100:
        raise HTTPException(status_code=422, detail="note limit reached")
    nid = _next_id
    _next_id += 1
    _notes[nid] = {"id": nid, "title": note.title, "body": note.body}
    return _notes[nid]


@app.get("/notes/{note_id}", response_model=NoteOut)
def get_note(note_id: int):
    if note_id not in _notes:
        raise HTTPException(status_code=404, detail=f"Note {note_id} not found")
    return _notes[note_id]


@app.get("/notes", response_model=list[NoteOut])
def list_notes():
    return list(_notes.values())


@app.delete("/notes/{note_id}", status_code=204)
def delete_note(note_id: int):
    if note_id not in _notes:
        raise HTTPException(status_code=404, detail=f"Note {note_id} not found")
    del _notes[note_id]
