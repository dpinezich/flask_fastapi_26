"""Wiring layer: provides FastAPI dependencies for the HTTP layer."""
from fastapi import Depends

from .repositories import InMemoryOrderRepository, OrderRepository
from .services import OrderService

# ── Singletons (for the demo) ────────────────────────────────────────────
_repo = InMemoryOrderRepository()


def get_repo() -> OrderRepository:
    return _repo


def get_service(repo: OrderRepository = Depends(get_repo)) -> OrderService:
    return OrderService(repo)
