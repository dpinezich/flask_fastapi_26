"""Background tasks demo: fire-and-forget after the response.

Run (from the course folder):
    cd 3-asynchronous-processing-performance-tuning/02-examples/background_tasks
    uvicorn app:app --reload --port 5201

Test:
    curl -X POST http://127.0.0.1:5201/orders -H 'content-type: application/json' \
        -d '{"sku": "A1", "qty": 2, "email": "a@b.com"}'

Watch the server log: the email is "sent" *after* the response.
"""
import time

from fastapi import BackgroundTasks, FastAPI
from pydantic import BaseModel

app = FastAPI(title="Background Tasks Demo")


class OrderIn(BaseModel):
    sku: str
    qty: int
    email: str


def send_email(email: str, order_id: int) -> None:
    # simulate SMTP
    time.sleep(2)
    print(f"[bg] Email to {email} for order {order_id} sent")


@app.post("/orders", status_code=201)
async def create_order(order: OrderIn, tasks: BackgroundTasks):
    # persist the order (simulated)
    order_id = 42
    # schedule sending the email *after* the response
    tasks.add_task(send_email, order.email, order_id)
    return {"id": order_id, "sku": order.sku, "qty": order.qty}
