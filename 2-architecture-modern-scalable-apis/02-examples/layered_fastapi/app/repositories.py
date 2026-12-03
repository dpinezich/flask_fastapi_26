"""Persistence layer: owns the data store, knows nothing about HTTP."""
from typing import Protocol

from .models import Order


class OrderRepository(Protocol):
    def add(self, order: Order) -> Order: ...
    def get(self, order_id: int) -> Order | None: ...
    def list(self) -> list[Order]: ...


class InMemoryOrderRepository:
    """Simple in-memory repository: good enough for the demo and tests."""

    def __init__(self) -> None:
        self._orders: dict[int, Order] = {}
        self._next_id = 1

    def reset(self) -> None:
        """Resets the store: public reset API for tests and demos."""
        self._orders.clear()
        self._next_id = 1

    def add(self, order: Order) -> Order:
        order.id = self._next_id
        self._orders[self._next_id] = order
        self._next_id += 1
        return order

    def get(self, order_id: int) -> Order | None:
        return self._orders.get(order_id)

    def list(self) -> list[Order]:
        return list(self._orders.values())
