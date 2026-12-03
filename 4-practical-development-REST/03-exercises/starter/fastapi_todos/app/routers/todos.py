"""HTTP endpoints — a thin translation layer.

Chapter 4 starter: the TODOs are the tasks from `ch04_exercise.md`.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..db import get_db
from ..schemas import TodoIn, TodoOut, TodoPatch
from ..services.todo_service import TodoNotFound, TodoService

router = APIRouter()


@router.post("", response_model=TodoOut, status_code=201)
def create_todo(payload: TodoIn, db: Session = Depends(get_db)):
    return TodoService(db).create(payload)


@router.get("", response_model=list[TodoOut])
def list_todos(
    done: bool | None = None,
    priority: int | None = Query(default=None, ge=1, le=5),
    # TODO Task 3: query parameter `q` (search term in the title, at least 1 character)
    #   and pass it on to the service
    db: Session = Depends(get_db),
):
    return TodoService(db).list_todos(done=done, priority=priority)


# TODO Task 4: POST /todos/bulk-done
#   Body {"ids": [1, 3, 7]} → response {"updated": 2}; empty list → 422.
#   Register fixed paths like /bulk-done before paths with a parameter like /{todo_id}.


# TODO Task 2 (live coding): GET /todos/{todo_id} → TodoOut, unknown ID → 404.
#   Template: patch_todo right below catches TodoNotFound in exactly this way.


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
