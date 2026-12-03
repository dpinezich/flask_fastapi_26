"""Business logic for todos."""
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from ..models import Todo
from ..schemas import TodoIn, TodoPatch


class TodoNotFound(Exception):
    pass


class TodoService:
    def __init__(self, db: Session):
        self.db = db

    def create(self, payload: TodoIn) -> Todo:
        todo = Todo(**payload.model_dump())
        self.db.add(todo)
        self.db.commit()
        self.db.refresh(todo)
        return todo

    # Deliberately not `list`: that name would shadow the builtin in the class body,
    # and `ids: list[int]` in bulk_done() then crashes on Python ≤ 3.13.
    def list_todos(
        self,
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
        return list(self.db.scalars(stmt))

    def get(self, todo_id: int) -> Todo:
        todo = self.db.get(Todo, todo_id)
        if todo is None:
            raise TodoNotFound(f"Todo {todo_id} not found")
        return todo

    def patch(self, todo_id: int, payload: TodoPatch) -> Todo:
        todo = self.get(todo_id)
        for key, value in payload.model_dump(exclude_unset=True).items():
            setattr(todo, key, value)
        self.db.commit()
        self.db.refresh(todo)
        return todo

    def delete(self, todo_id: int) -> None:
        todo = self.get(todo_id)
        self.db.delete(todo)
        self.db.commit()

    def bulk_done(self, ids: list[int]) -> int:
        """Sets done=True for all IDs; unknown IDs are not counted."""
        stmt = update(Todo).where(Todo.id.in_(ids)).values(done=True)
        result = self.db.execute(stmt)
        self.db.commit()
        return result.rowcount
