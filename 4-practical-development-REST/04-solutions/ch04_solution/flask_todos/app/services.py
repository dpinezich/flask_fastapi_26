"""Domain service — this is where the business rules live."""
from sqlalchemy import select, update

from .extensions import db
from .models import Todo
from .schemas import TodoIn, TodoPatch


class TodoNotFound(Exception):
    pass


class TodoService:
    @staticmethod
    def create(payload: TodoIn) -> Todo:
        todo = Todo(
            title=payload.title,
            done=payload.done,
            priority=payload.priority,
            due_at=payload.due_at,
        )
        db.session.add(todo)
        db.session.commit()
        return todo

    # Deliberately not `list`: that name would shadow the builtin in the class body,
    # and `ids: list[int]` in bulk_done() then crashes on Python ≤ 3.13.
    @staticmethod
    def list_todos(
        done: bool | None = None,
        priority: int | None = None,
        q: str | None = None,
        after_id: int | None = None,
        limit: int | None = None,
    ) -> list[Todo]:
        stmt = select(Todo)
        if done is not None:
            stmt = stmt.where(Todo.done == done)
        if priority is not None:
            stmt = stmt.where(Todo.priority == priority)
        if q is not None:
            # Substring, case-insensitive; autoescape: % and _ in the search term are
            # ordinary characters. SQLite only folds ASCII: "CAFÉ" does not find "café".
            stmt = stmt.where(Todo.title.icontains(q, autoescape=True))
        if after_id is not None:
            # Keyset: continue where the last page ended
            stmt = stmt.where(Todo.id > after_id)
        stmt = stmt.order_by(Todo.id.asc())
        if limit is not None:
            stmt = stmt.limit(limit)
        return list(db.session.scalars(stmt))

    @staticmethod
    def get(todo_id: int) -> Todo:
        todo = db.session.get(Todo, todo_id)
        if todo is None:
            raise TodoNotFound(f"Todo {todo_id} not found")
        return todo

    @staticmethod
    def patch(todo_id: int, payload: TodoPatch) -> Todo:
        todo = TodoService.get(todo_id)
        data = payload.model_dump(exclude_unset=True)
        for key, value in data.items():
            setattr(todo, key, value)
        db.session.commit()
        return todo

    @staticmethod
    def delete(todo_id: int) -> None:
        todo = TodoService.get(todo_id)
        db.session.delete(todo)
        db.session.commit()

    @staticmethod
    def bulk_done(ids: list[int]) -> int:
        """Sets done=True for all IDs; unknown IDs are not counted."""
        stmt = update(Todo).where(Todo.id.in_(ids)).values(done=True)
        result = db.session.execute(stmt)
        db.session.commit()
        return result.rowcount
