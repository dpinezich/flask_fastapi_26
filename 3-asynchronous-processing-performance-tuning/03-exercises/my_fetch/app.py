"""Starter — exercise for chapter 3: making sync vs. async measurable.

`/sync-serial` is already fully implemented as an example.
Add `/async-serial` and `/async-parallel` (see TODOs below).

Prerequisite: the delay server is running (`02-examples/delay_server/`, port 5290).

Run (from the course folder):
    cd 3-asynchronous-processing-performance-tuning/03-exercises/my_fetch
    uvicorn app:app --reload --port 5210
"""
import asyncio
import os
import time

import httpx
from fastapi import FastAPI

app = FastAPI(title="Sync vs. Async Benchmark")

# The local delay server (02-examples/delay_server/, port 5290) responds after 1 s;
# https://httpbin.org/delay/1 also works via the DELAY_URL environment variable
URL = os.environ.get("DELAY_URL", "http://127.0.0.1:5290/delay/1")
N = 3


@app.get("/sync-serial")
def sync_serial():
    t0 = time.perf_counter()
    with httpx.Client(timeout=10) as client:
        for _ in range(N):
            client.get(URL)
    return {"elapsed_s": round(time.perf_counter() - t0, 2), "mode": "sync-serial"}


# TODO 1: GET /async-serial
#   - `async def` handler with `httpx.AsyncClient`
#   - `await client.get(URL)` three times ONE AFTER ANOTHER (loop as above)
#   - measure the time and return it as JSON, as above


# TODO 2: GET /async-parallel
#   - `async def` handler with `httpx.AsyncClient`
#   - start three calls IN PARALLEL: `await asyncio.gather(...)`
#   - measure the time and return it as JSON, as above
