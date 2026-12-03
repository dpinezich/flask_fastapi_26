"""HTTP endpoints — a thin translation layer."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..db import get_db
from ..schemas import BulkDoneIn, BulkDoneOut, TodoIn, TodoOut, TodoPatch
from ..services.todo_service import TodoNotFound, TodoService

router = APIRouter()


@router.post("", response_model=TodoOut, status_code=201)
def create_todo(payload: TodoIn, db: Session = Depends(get_db)):
    return TodoService(db).create(payload)


@router.get("", response_model=list[TodoOut])
def list_todos(
    done: bool | None = None,
    priority: int | None = Query(default=None, ge=1, le=5),
    q: str | None = Query(default=None, min_length=1),
    after_id: int | None = Query(default=None, ge=0),
    limit: int | None = Query(default=None, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return TodoService(db).list_todos(
        done=done, priority=priority, q=q, after_id=after_id, limit=limit
    )


# Good habit: register fixed paths before paths with parameters
@router.post("/bulk-done", response_model=BulkDoneOut)
def bulk_done(payload: BulkDoneIn, db: Session = Depends(get_db)):
    updated = TodoService(db).bulk_done(payload.ids)
    return BulkDoneOut(updated=updated)


@router.get("/{todo_id}", response_model=TodoOut)
def get_todo(todo_id: int, db: Session = Depends(get_db)):
    try:
        return TodoService(db).get(todo_id)
    except TodoNotFound as e:
        raise HTTPException(404, str(e)) from e


@router.patch("/{todo_id}", response_model=TodoOut)
def patch_todo(todo_id: int, payload: TodoPatch, db: Session = Depends(get_db)):
    try:
        return TodoService(db).patch(todo_id, payload)
    except TodoNotFound as e:
        raise HTTPException(404, str(e)) from e


@router.delete("/{todo_id}", status_code=204)
def delete_todo(todo_id: int, db: Session = Depends(get_db)):
    try:
        TodoService(db).delete(todo_id)
    except TodoNotFound as e:
        raise HTTPException(404, str(e)) from e
