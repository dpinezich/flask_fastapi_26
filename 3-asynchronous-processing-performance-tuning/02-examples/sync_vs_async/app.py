"""Demo: the same blocking code in `def` and in `async def`.

Shows:
    - `def` handler: runs in the thread pool, the event loop stays free
    - `async def` with a sync client: blocks the event loop for every request
    - the timer inside the handler does not see the blockage, only the client does (`curl -w`)

Prerequisite: the delay server is running (`02-examples/delay_server/`, port 5290).

Run (from the course folder):
    cd 3-asynchronous-processing-performance-tuning/02-examples/sync_vs_async
    uvicorn app:app --port 5200

Test:
    curl -s -w "  %{time_total} s\\n" http://127.0.0.1:5200/blocking    # ~3 s
    curl -s -w "  %{time_total} s\\n" http://127.0.0.1:5200/bad-async   # ~3 s, blocks the loop
"""
import os
import time

import httpx
from fastapi import FastAPI

app = FastAPI(title="Sync vs. Async Demo")

# The local delay server responds after 1 s; httpbin.org also works via environment variable
URL = os.environ.get("DELAY_URL", "http://127.0.0.1:5290/delay/1")
N = 3


@app.get("/blocking")
def blocking_fetch():
    """Three HTTP calls one after another with a sync client.

    OK here: FastAPI runs `def` handlers in the AnyIO thread pool, so the
    event loop stays free. The same code in `async def` blocks the event
    loop for 3 seconds (see /bad-async).
    """
    t0 = time.perf_counter()
    with httpx.Client(timeout=10) as client:
        for _ in range(N):
            client.get(URL)
    return {"elapsed_s": round(time.perf_counter() - t0, 2), "mode": "blocking"}


@app.get("/bad-async")
async def bad_async_fetch():
    """BAD: a sync client in an async handler blocks the event loop."""
    t0 = time.perf_counter()
    with httpx.Client(timeout=10) as client:  # sync in async!
        for _ in range(N):
            client.get(URL)
    return {"elapsed_s": round(time.perf_counter() - t0, 2), "mode": "bad-async"}
