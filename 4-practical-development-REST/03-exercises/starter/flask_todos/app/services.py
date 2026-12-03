"""Domain service — this is where the business rules live."""
from sqlalchemy import select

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
    def list_todos(done: bool | None = None, priority: int | None = None) -> list[Todo]:
        # TODO Task 3: add the parameter `q: str | None = None`
        stmt = select(Todo)
        if done is not None:
            stmt = stmt.where(Todo.done == done)
        if priority is not None:
            stmt = stmt.where(Todo.priority == priority)
        # TODO Task 3: if q is set, only todos whose title contains q
        #   (case-insensitive, % and _ in the search term are normal characters)
        return list(db.session.scalars(stmt.order_by(Todo.id.asc())))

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

    # TODO Task 4: bulk_done(ids: list[int]) -> int (as a @staticmethod)
    #   sets done=True for all ids with ONE UPDATE statement
    #   and returns the number of affected rows
