"""HTTP endpoints — a thin translation layer.

Chapter 4 starter (stretch: the same tasks in Flask). The TODOs are the tasks from
`ch04_exercise.md`.
"""
from flask import Blueprint, abort, jsonify, request
from pydantic import ValidationError

from ..schemas import TodoIn, TodoPatch
from ..services import TodoNotFound, TodoService

bp = Blueprint("todos", __name__)


def _validation_error(e: ValidationError):
    return jsonify({"detail": e.errors()}), 422


@bp.post("")
def create_todo():
    try:
        payload = TodoIn.model_validate(request.get_json(silent=True) or {})
    except ValidationError as e:
        return _validation_error(e)
    todo = TodoService.create(payload)
    return jsonify(todo.to_dict()), 201


@bp.get("")
def list_todos():
    done = request.args.get("done", type=lambda v: v.lower() == "true")
    priority = request.args.get("priority", type=int)
    # TODO Task 3: read `q` from request.args; empty string → abort(422, ...)
    if priority is not None and not (1 <= priority <= 5):
        abort(422, description="priority must be in 1..5")
    todos = TodoService.list_todos(done=done, priority=priority)
    return jsonify([t.to_dict() for t in todos])


# TODO Task 4: POST /todos/bulk-done
#   Validate the body with BulkDoneIn (like create_todo), response {"updated": n}.


# TODO Task 2: GET /todos/<int:todo_id>, unknown ID → 404.
#   The instructor typed this code live (slide "CRUD — Flask live");
#   patch_todo below catches TodoNotFound in exactly this way.


@bp.patch("/<int:todo_id>")
def patch_todo(todo_id: int):
    try:
        payload = TodoPatch.model_validate(request.get_json(silent=True) or {})
    except ValidationError as e:
        return _validation_error(e)
    try:
        todo = TodoService.patch(todo_id, payload)
    except TodoNotFound as e:
        abort(404, description=str(e))
    return jsonify(todo.to_dict())


@bp.delete("/<int:todo_id>")
def delete_todo(todo_id: int):
    try:
        TodoService.delete(todo_id)
    except TodoNotFound as e:
        abort(404, description=str(e))
    return "", 204
