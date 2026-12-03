"""Flat single-file orders API, deliberately written as an anti-pattern.

Same functionality as ../layered_fastapi/, but without layers:
HTTP parsing, validation, business rules and persistence mixed together.

The slide "Symptoms of decay" names the problems you can see here.
See README.md for the mapping table.
"""
from fastapi import FastAPI, HTTPException

app = FastAPI(title="Flat Orders API (Anti-Pattern Demo)", version="0.1.0")

# Global mutable state: no repository, no wrapper, just a dict.
ORDERS: dict[int, dict] = {}
NEXT_ID = 1


@app.post("/orders", status_code=201)
def create_order(payload: dict):
    # Validation: hard-coded, undocumented, no structured errors.
    sku = payload.get("sku")
    qty = payload.get("qty")
    if not isinstance(sku, str) or not (1 <= len(sku) <= 32):
        raise HTTPException(422, "sku invalid")
    if not isinstance(qty, int) or qty < 1 or qty > 1000:
        raise HTTPException(422, "qty invalid")

    # Business rule + persistence + ID assignment in one function.
    global NEXT_ID
    order = {"id": NEXT_ID, "sku": sku, "qty": qty}
    ORDERS[NEXT_ID] = order
    NEXT_ID += 1
    return order


@app.get("/orders/{order_id}")
def get_order(order_id: int):
    order = ORDERS.get(order_id)
    if order is None:
        raise HTTPException(404, f"Order {order_id} not found")
    return order


@app.get("/orders")
def list_orders():
    return list(ORDERS.values())
