"""FastAPI twin — identical endpoints to flask_app."""
import asyncio
import hashlib
import os

import httpx
from fastapi import FastAPI

app = FastAPI()

# Default: /slow-io waits 1 s locally (works offline, no third-party load in the benchmark).
# For a real HTTP call: set SLOW_IO_URL=https://httpbin.org/delay/1.
SLOW_IO_URL = os.environ.get("SLOW_IO_URL")


@app.get("/hello")
async def hello():
    return {"msg": "hi"}


@app.get("/slow-io")
async def slow_io():
    if SLOW_IO_URL:
        async with httpx.AsyncClient(timeout=5) as client:
            r = await client.get(SLOW_IO_URL)
        return {"waited": "http", "length": len(r.text)}
    # Non-blocking wait: the event loop serves other requests in the meantime.
    await asyncio.sleep(1)
    return {"waited": "sleep", "seconds": 1}


@app.get("/slow-cpu")
async def slow_cpu():
    # CPU-bound: 300k iterations ≈ clearly measurable milliseconds.
    # Careful, teaching moment: `async def` does NOT help here, because the
    # loop blocks the event loop for as long as it computes. Async only
    # parallelises I/O waiting, not CPU work.
    h = hashlib.sha256()
    for i in range(300_000):
        h.update(str(i).encode())
    return {"digest": h.hexdigest()[:16]}


@app.get("/livez")
async def livez():
    return {"ok": True}
