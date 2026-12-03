"""HTTP endpoints — a thin translation layer."""
from flask import Blueprint, abort, jsonify, request
from pydantic import ValidationError

from ..schemas import BulkDoneIn, TodoIn, TodoPatch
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
    q = request.args.get("q")
    after_id = request.args.get("after_id", type=int)
    limit = request.args.get("limit", type=int)
    if priority is not None and not (1 <= priority <= 5):
        abort(422, description="priority must be in 1..5")
    if q == "":
        abort(422, description="q must not be empty")
    if limit is not None and not (1 <= limit <= 100):
        abort(422, description="limit must be in 1..100")
    todos = TodoService.list_todos(
        done=done, priority=priority, q=q, after_id=after_id, limit=limit
    )
    return jsonify([t.to_dict() for t in todos])


@bp.post("/bulk-done")
def bulk_done():
    try:
        payload = BulkDoneIn.model_validate(request.get_json(silent=True) or {})
    except ValidationError as e:
        return _validation_error(e)
    updated = TodoService.bulk_done(payload.ids)
    return jsonify({"updated": updated})


@bp.get("/<int:todo_id>")
def get_todo(todo_id: int):
    try:
        todo = TodoService.get(todo_id)
    except TodoNotFound as e:
        abort(404, description=str(e))
    return jsonify(todo.to_dict())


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
