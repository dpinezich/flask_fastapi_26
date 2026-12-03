"""Pydantic IO schemas — request bodies and response models."""
from datetime import datetime, timezone

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator


class TodoIn(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    done: bool = False
    priority: int = Field(default=3, ge=1, le=5)
    due_at: AwareDatetime | None = None  # no time zone → 422

    @field_validator("due_at")
    @classmethod
    def due_at_to_utc(cls, v: datetime | None) -> datetime | None:
        return v.astimezone(timezone.utc) if v else v  # always UTC internally


class TodoPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=120)
    done: bool | None = None
    priority: int | None = Field(default=None, ge=1, le=5)
    due_at: AwareDatetime | None = None

    @field_validator("due_at")
    @classmethod
    def due_at_to_utc(cls, v: datetime | None) -> datetime | None:
        return v.astimezone(timezone.utc) if v else v


class TodoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    done: bool
    priority: int
    due_at: datetime | None
    created_at: datetime


class BulkDoneIn(BaseModel):
    ids: list[int] = Field(min_length=1)


class BulkDoneOut(BaseModel):
    updated: int
