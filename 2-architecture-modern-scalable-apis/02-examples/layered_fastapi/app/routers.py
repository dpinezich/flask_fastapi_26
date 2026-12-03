"""HTTP layer: deliberately thin. Translates HTTP ↔ service calls."""
from fastapi import APIRouter, Depends, HTTPException

from .dependencies import get_service
from .models import CreateOrderCommand, Order, OrderOut
from .services import DomainError, OrderService

router = APIRouter(prefix="/orders", tags=["orders"])


def _to_out(order: Order) -> OrderOut:
    return OrderOut(id=order.id, sku=order.sku, qty=order.qty)


@router.post("", response_model=OrderOut, status_code=201)
def create_order(cmd: CreateOrderCommand, svc: OrderService = Depends(get_service)):
    try:
        return _to_out(svc.create(cmd))
    except DomainError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


@router.get("/{order_id}", response_model=OrderOut)
def get_order(order_id: int, svc: OrderService = Depends(get_service)):
    try:
        return _to_out(svc.get(order_id))
    except DomainError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e


@router.get("", response_model=list[OrderOut])
def list_orders(svc: OrderService = Depends(get_service)):
    return [_to_out(o) for o in svc.list_all()]
