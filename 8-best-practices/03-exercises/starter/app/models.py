"""Domain DTOs — given, not part of the exercise."""
from pydantic import BaseModel, ConfigDict, Field


class NoteIn(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    body: str = ""


class NotePatch(BaseModel):
    """Partial update — all fields optional."""

    title: str | None = Field(default=None, min_length=1, max_length=120)
    body: str | None = None


class NoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    body: str
    owner: str
