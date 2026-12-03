"""Business logic for todos."""
from sqlalchemy import select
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
    def list_todos(self, done: bool | None = None, priority: int | None = None) -> list[Todo]:
        # TODO Task 3: add the parameter `q: str | None = None`
        stmt = select(Todo)
        if done is not None:
            stmt = stmt.where(Todo.done == done)
        if priority is not None:
            stmt = stmt.where(Todo.priority == priority)
        # TODO Task 3: if q is set, only todos whose title contains q
        #   (case-insensitive, % and _ in the search term are normal characters)
        return list(self.db.scalars(stmt.order_by(Todo.id.asc())))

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

    # TODO Task 4: bulk_done(self, ids: list[int]) -> int
    #   sets done=True for all ids with ONE UPDATE statement
    #   and returns the number of affected rows
