"""Long-lived connections with FastAPI: WebSocket chat, server-sent events, streaming.

Run (from the course folder):
    cd 3-asynchronous-processing-performance-tuning/02-examples/live_connections
    uvicorn fastapi_app:app --reload --port 5202
Open:
    http://127.0.0.1:5202/                → chat + live ticker in the browser (open two tabs!)
    curl -N http://127.0.0.1:5202/events  → SSE stream in the terminal
    curl -s "http://127.0.0.1:5202/export.csv?rows=1000000" | wc -l
                                          → streamed CSV download (default 100,000 rows)
"""
import asyncio
from collections.abc import AsyncIterator
from datetime import datetime, timezone

from fastapi import FastAPI, Query, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.sse import EventSourceResponse
from pydantic import BaseModel

app = FastAPI(title="Live Connections Demo")


# ── WebSocket: chat with broadcast ───────────────────────────────────────
class ChatRoom:
    """Holds all open connections. Per process only: with --workers 4
    you need a shared channel (e.g. Redis Pub/Sub)."""

    def __init__(self) -> None:
        self.clients: set[WebSocket] = set()

    async def join(self, ws: WebSocket) -> None:
        await ws.accept()
        self.clients.add(ws)

    def leave(self, ws: WebSocket) -> None:
        self.clients.discard(ws)

    async def broadcast(self, text: str) -> None:
        for client in list(self.clients):
            await client.send_text(text)


room = ChatRoom()


@app.websocket("/ws/chat")
async def chat(ws: WebSocket, name: str = "anonymous"):
    await room.join(ws)
    await room.broadcast(f"→ {name} is here ({len(room.clients)} online)")
    try:
        while True:
            msg = await ws.receive_text()  # waits without blocking the worker
            await room.broadcast(f"{name}: {msg}")
    except WebSocketDisconnect:
        # client closed the tab: clean up instead of a traceback in the log
        room.leave(ws)
        await room.broadcast(f"← {name} has left ({len(room.clients)} online)")


# ── Server-sent events: server → client ──────────────────────────────────
class Tick(BaseModel):
    n: int
    time: str


@app.get("/events", response_class=EventSourceResponse)
async def events(
    count: int = Query(10, ge=1, le=1000), interval: float = Query(1.0, ge=0, le=10)
) -> AsyncIterator[Tick]:
    """Each `yield` becomes an SSE event (`data: {...}`); FastAPI encodes it itself."""
    for n in range(1, count + 1):
        yield Tick(n=n, time=datetime.now(timezone.utc).strftime("%H:%M:%S"))
        await asyncio.sleep(interval)


# ── Streaming: large responses piece by piece ────────────────────────────
@app.get("/export.csv")
async def export_csv(rows: int = Query(100_000, ge=1, le=1_000_000)) -> StreamingResponse:
    """Generates the CSV line by line. Memory stays small, no matter how many rows."""

    async def generate() -> AsyncIterator[str]:
        yield "id,value\n"
        for i in range(rows):
            yield f"{i},{i * i}\n"

    return StreamingResponse(
        generate(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="export.csv"'},
    )


# ── Mini client in the browser ───────────────────────────────────────────
PAGE = """<!doctype html>
<meta charset="utf-8"><title>Live Demo</title>
<style>body{font:16px system-ui;max-width:40rem;margin:2rem auto}
#log{border:1px solid #ccc;height:14rem;overflow:auto;padding:.5rem}</style>
<h2>WebSocket chat</h2>
<div id="log"></div>
<form id="f"><input id="msg" autocomplete="off" placeholder="Message"> <button>Send</button></form>
<h2>SSE ticker</h2>
<p id="tick">waiting …</p>
<script>
const name = prompt("Your name?") || "anonymous";
const ws = new WebSocket(`ws://${location.host}/ws/chat?name=${encodeURIComponent(name)}`);
const log = document.getElementById("log");
ws.onmessage = e => { log.innerHTML += `<div>${e.data.replace(/</g,"&lt;")}</div>`; log.scrollTop = 1e9; };
document.getElementById("f").onsubmit = e => {
  e.preventDefault(); const m = document.getElementById("msg"); ws.send(m.value); m.value = "";
};
const es = new EventSource("/events?count=1000");
es.onmessage = e => { const t = JSON.parse(e.data); document.getElementById("tick").textContent = `#${t.n} at ${t.time} UTC`; };
</script>
"""


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def index() -> str:
    return PAGE
