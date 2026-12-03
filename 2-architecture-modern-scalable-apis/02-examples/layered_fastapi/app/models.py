"""Domain and DTO models: pure data, no knowledge of HTTP or the DB."""
from dataclasses import dataclass

from pydantic import BaseModel, Field


# ── Domain entity (the 'truth' inside the service) ──────────────────────────
@dataclass
class Order:
    sku: str
    qty: int
    id: int | None = None


# ── DTOs (at the HTTP boundary) ──────────────────────────────────────────────
class CreateOrderCommand(BaseModel):
    sku: str = Field(min_length=1, max_length=32)
    qty: int = Field(ge=1, le=1000)


class OrderOut(BaseModel):
    id: int
    sku: str
    qty: int
