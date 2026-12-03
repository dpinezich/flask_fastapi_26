"""Business logic: the heart of the application. No HTTP, no DB details."""
from .models import CreateOrderCommand, Order
from .repositories import OrderRepository

MAX_OPEN_ORDERS = 100


class DomainError(Exception):
    """Base class for business rule violations."""


class OrderService:
    def __init__(self, repo: OrderRepository):
        self._repo = repo

    def create(self, cmd: CreateOrderCommand) -> Order:
        # Business rule: demo limit. It needs repository state and therefore
        # CANNOT be expressed in the DTO schema (Pydantic).
        if len(self._repo.list()) >= MAX_OPEN_ORDERS:
            raise DomainError("order limit reached")
        return self._repo.add(Order(sku=cmd.sku, qty=cmd.qty))

    def get(self, order_id: int) -> Order:
        order = self._repo.get(order_id)
        if order is None:
            raise DomainError(f"Order {order_id} not found")
        return order

    def list_all(self) -> list[Order]:
        return self._repo.list()
