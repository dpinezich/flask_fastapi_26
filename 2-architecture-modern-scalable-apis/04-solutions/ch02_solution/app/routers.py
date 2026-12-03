"""HTTP layer: translates between HTTP and services. Deliberately thin."""
from fastapi import APIRouter, Depends, HTTPException

from .dependencies import get_service
from .models import Note, NoteIn, NoteOut
from .services import DomainError, NoteNotFound, NoteService

router = APIRouter(prefix="/notes", tags=["notes"])


def _to_out(note: Note) -> NoteOut:
    return NoteOut(id=note.id, title=note.title, body=note.body)


@router.post("", response_model=NoteOut, status_code=201)
def create_note(payload: NoteIn, svc: NoteService = Depends(get_service)):
    try:
        return _to_out(svc.create(payload))
    except DomainError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


@router.get("/{note_id}", response_model=NoteOut)
def get_note(note_id: int, svc: NoteService = Depends(get_service)):
    try:
        return _to_out(svc.get(note_id))
    except NoteNotFound as e:
        raise HTTPException(status_code=404, detail=str(e)) from e


@router.get("", response_model=list[NoteOut])
def list_notes(svc: NoteService = Depends(get_service)):
    return [_to_out(n) for n in svc.list_all()]


@router.put("/{note_id}", response_model=NoteOut)
def replace_note(note_id: int, payload: NoteIn, svc: NoteService = Depends(get_service)):
    """Stretch: PUT replaces the whole note. Unknown ID → 404 (the server assigns IDs)."""
    try:
        return _to_out(svc.replace(note_id, payload))
    except NoteNotFound as e:  # check before DomainError: NoteNotFound is a subclass
        raise HTTPException(status_code=404, detail=str(e)) from e
    except DomainError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


@router.delete("/{note_id}", status_code=204)
def delete_note(note_id: int, svc: NoteService = Depends(get_service)):
    try:
        svc.delete(note_id)
    except NoteNotFound as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
