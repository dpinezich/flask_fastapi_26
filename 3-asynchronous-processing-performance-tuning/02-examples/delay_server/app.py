"""Delay server — artificial I/O for chapter 3 (replaces httpbin.org/delay).

Responds after exactly `seconds` seconds. Waits with `asyncio.sleep`, so it serves
any number of requests at the same time. Runs locally, without internet or Docker.

Run (from the course folder, in its own terminal, keep it running during demo and exercise):
    cd 3-asynchronous-processing-performance-tuning/02-examples/delay_server
    uvicorn app:app --port 5290

Test:
    curl -s -w "  %{time_total} s\\n" http://127.0.0.1:5290/delay/1
"""
import asyncio

from fastapi import FastAPI, Path

app = FastAPI(title="Delay server")


@app.get("/delay/{seconds}")
async def delay(seconds: float = Path(ge=0, le=10)) -> dict[str, float]:
    """Waits `seconds` seconds, then responds (like httpbin `/delay/{n}`)."""
    await asyncio.sleep(seconds)
    return {"delay": seconds}
