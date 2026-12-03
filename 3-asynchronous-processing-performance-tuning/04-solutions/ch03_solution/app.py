"""Sample solution — sync vs. async fetch endpoints with timing.

Prerequisite: the delay server is running (`02-examples/delay_server/`, port 5290).

Run (from the course folder):
    cd 3-asynchronous-processing-performance-tuning/04-solutions/ch03_solution
    uvicorn app:app --port 5210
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


@app.get("/async-serial")
async def async_serial():
    t0 = time.perf_counter()
    async with httpx.AsyncClient(timeout=10) as client:
        for _ in range(N):
            await client.get(URL)
    return {"elapsed_s": round(time.perf_counter() - t0, 2), "mode": "async-serial"}


@app.get("/async-parallel")
async def async_parallel():
    t0 = time.perf_counter()
    async with httpx.AsyncClient(timeout=10) as client:
        await asyncio.gather(*[client.get(URL) for _ in range(N)])
    return {"elapsed_s": round(time.perf_counter() - t0, 2), "mode": "async-parallel"}


@app.get("/blocking-evil")
async def blocking_evil():
    """Shows how a blocking call in `async def` destroys concurrency."""
    t0 = time.perf_counter()
    time.sleep(3)  # ← blocks the event loop
    return {"elapsed_s": round(time.perf_counter() - t0, 2), "mode": "blocking-evil"}
