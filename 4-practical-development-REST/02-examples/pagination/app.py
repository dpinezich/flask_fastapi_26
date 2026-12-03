"""Pagination: offset vs. keyset (cursor) with SQLAlchemy 2.0.

Run (course venv active, from the course folder):
    cd 4-practical-development-REST/02-examples/pagination
    uvicorn app:app --reload --port 5310
Try it out:
    curl 'http://127.0.0.1:5310/offset/todos?limit=3&offset=6'
    curl 'http://127.0.0.1:5310/cursor/todos?limit=3'          → note meta.next_cursor
    curl 'http://127.0.0.1:5310/cursor/todos?limit=3&cursor=<next_cursor>'
Measure:
    python measure.py    → offset vs. keyset as page depth grows
"""
import base64
import binascii
import json
import os
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

from fastapi import Depends, FastAPI, HTTPException, Query, Response
from pydantic import BaseModel
from sqlalchemy import DateTime, Index, String, create_engine, func, insert, select, tuple_
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker
from sqlalchemy.pool import StaticPool

SEED_ROWS = int(os.getenv("SEED_ROWS", "200"))

# In-memory SQLite so the example doesn't need a file.
# StaticPool: all sessions share the same connection (otherwise every DB would be empty).
engine = create_engine(
    "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
)
SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    pass


class Todo(Base):
    __tablename__ = "todos"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    # Keyset needs an index on exactly the sort key
    __table_args__ = (Index("ix_todos_created_id", "created_at", "id"),)


def seed(n: int) -> None:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    rows = [
        # Every 10 todos share a timestamp → id needed as a tie-breaker
        {"id": i, "title": f"Todo {i}", "created_at": start + timedelta(minutes=i // 10)}
        for i in range(1, n + 1)
    ]
    with engine.begin() as conn:
        conn.execute(insert(Todo), rows)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    seed(SEED_ROWS)
    yield


app = FastAPI(title="Pagination-Demo", lifespan=lifespan)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class TodoOut(BaseModel):
    id: int
    title: str
    created_at: datetime


class OffsetMeta(BaseModel):
    total: int
    limit: int
    offset: int


class OffsetPage(BaseModel):
    data: list[TodoOut]
    meta: OffsetMeta


class CursorMeta(BaseModel):
    limit: int
    next_cursor: str | None


class CursorPage(BaseModel):
    data: list[TodoOut]
    meta: CursorMeta


# ── Offset: simple, but the DB counts from the start for every page ─────
@app.get("/offset/todos", response_model=OffsetPage)
def list_offset(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    stmt = select(Todo).order_by(Todo.created_at, Todo.id).limit(limit).offset(offset)
    total = db.scalar(select(func.count()).select_from(Todo))
    return {"data": db.scalars(stmt).all(), "meta": {"total": total, "limit": limit, "offset": offset}}


# ── Keyset: "give me everything after this key" ──────────────────────────
def encode_cursor(todo: Todo) -> str:
    raw = json.dumps({"c": todo.created_at.isoformat(), "id": todo.id})
    return base64.urlsafe_b64encode(raw.encode()).decode()


def decode_cursor(cursor: str) -> tuple[datetime, int]:
    try:
        data = json.loads(base64.urlsafe_b64decode(cursor))
        return datetime.fromisoformat(data["c"]), int(data["id"])
    except (binascii.Error, ValueError, KeyError, TypeError) as e:
        # A broken cursor is a client error, not a 500
        raise HTTPException(400, "Invalid cursor") from e


@app.get("/cursor/todos", response_model=CursorPage)
def list_cursor(
    response: Response,
    limit: int = Query(20, ge=1, le=100),
    cursor: str | None = None,
    db: Session = Depends(get_db),
):
    stmt = select(Todo).order_by(Todo.created_at, Todo.id).limit(limit + 1)
    if cursor:
        created_at, last_id = decode_cursor(cursor)
        # Row comparison (created_at, id) > (…, …): uses the index directly
        stmt = stmt.where(tuple_(Todo.created_at, Todo.id) > (created_at, last_id))
    rows = db.scalars(stmt).all()

    # Fetch one row more than needed: that tells us whether there is more
    has_more = len(rows) > limit
    rows = rows[:limit]
    next_cursor = encode_cursor(rows[-1]) if has_more else None
    if next_cursor:
        response.headers["Link"] = f'</cursor/todos?limit={limit}&cursor={next_cursor}>; rel="next"'
    return {"data": rows, "meta": {"limit": limit, "next_cursor": next_cursor}}
