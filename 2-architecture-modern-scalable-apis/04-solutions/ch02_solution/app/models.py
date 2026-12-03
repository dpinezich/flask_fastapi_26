"""Domain entity + HTTP DTOs."""
from dataclasses import dataclass

from pydantic import BaseModel, Field


@dataclass
class Note:
    title: str
    body: str
    id: int | None = None


class NoteIn(BaseModel):
    title: str = Field(min_length=1, max_length=80)
    body: str = Field(max_length=10_000)


class NoteOut(BaseModel):
    id: int
    title: str
    body: str
