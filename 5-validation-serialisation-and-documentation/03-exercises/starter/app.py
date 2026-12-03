"""Starter — minimal Users API with very lax validation.

Your task (see ../ch05_exercise.md): tighten the schemas, add validators and docs.

Start (in this starter's folder):
    uvicorn app:app --reload --port 5410
"""
from datetime import date, datetime, timezone

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Users API — starter", version="0.0.1")


class UserIn(BaseModel):
    username: str
    email: str
    age: int
    birthday: date
    website: str | None = None


class UserOut(BaseModel):
    id: int
    username: str
    email: str
    age: int
    birthday: date
    website: str | None
    created_at: datetime


_users: dict[int, UserOut] = {}
_next_id = 1


@app.post("/users", response_model=UserOut, status_code=201)
def create_user(payload: UserIn):
    global _next_id
    uid = _next_id
    _next_id += 1
    out = UserOut(id=uid, created_at=datetime.now(timezone.utc), **payload.model_dump())
    _users[uid] = out
    return out


@app.get("/users/{user_id}", response_model=UserOut)
def get_user(user_id: int):
    if user_id not in _users:
        raise HTTPException(404, "user not found")
    return _users[user_id]
