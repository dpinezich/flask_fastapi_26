---
layout: cover
title: "Ch03 — Async & Performance"
controls: false
fonts:
  sans: Lato
  mono: JetBrains Mono
  weights: '300,400,700,900'
---

# Async & Performance
## Tuning for Web APIs

**Modern Python APIs — Day 1, Chapter 3**

---

# Today

1. Why **async** at all?
2. `async` / `await` and the **event loop**
3. **WSGI vs. ASGI**
4. When does async help? When doesn't it?
5. **Background tasks & queues**
6. Servers: Uvicorn, Gunicorn, Hypercorn
7. **Measuring:** sync vs. async endpoints

---

# The problem

A typical API request:

```
  2 ms  → parse request
  5 ms  → authenticate user
 40 ms  → DB query
120 ms  → HTTP call to external API
 10 ms  → render response
───────
177 ms  total
```

**~90%** of this time (160 of 177 ms): **waiting** on the network or disk.

> If a thread could serve *other* requests while it waits, that would be very efficient.

---

# Sync model

```mermaid
gantt
    title One worker, one request at a time
    dateFormat X
    axisFormat %s ms
    section Worker 1
    Req A :a1, 0, 100
    Req B :a2, 100, 200
    section Worker 2
    Req C :a3, 0, 100
    section Worker 3
    Req D :a4, 0, 100
```

- **1 worker = 1 request** at a time
- More concurrency → more workers → more RAM
- Typical: Gunicorn with 4–8 worker processes

---
class: dense
---

# Async model

```mermaid
gantt
    title One worker, many requests at once (while waiting)
    dateFormat X
    axisFormat %s ms
    section Worker 1
    Req A (CPU) :a1, 0, 10
    Req A (await DB) :crit, a2, 10, 50
    Req B (CPU) :a3, 10, 20
    Req B (await DB) :crit, a4, 20, 60
    Req A (resume) :a5, 60, 70
    Req B (resume) :a6, 70, 80
```

- **1 worker = many requests** at once (in the waiting state)
- Red blocks = `await`: the loop switches to the next task
- When the I/O response arrives → the worker carries on
- Far less memory overhead

> **Async only shows its strength when there's a lot of waiting.**

---

# `async def` and `await`

```python
async def fetch(url: str) -> str:
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        return response.text

async def main():
    results = await asyncio.gather(
        fetch("https://a.example.com"),
        fetch("https://b.example.com"),
        fetch("https://c.example.com"),
    )
    print(results)

asyncio.run(main())
```

**Key:** `async def` returns a **coroutine**, not a result.
`await` runs the coroutine and gives you the value.

---

# The event loop

```mermaid
stateDiagram-v2
    direction LR
    [*] --> runnable
    runnable --> running: loop picks task
    running --> paused: await I/O
    paused --> runnable: I/O ready
    running --> [*]: task done
```

- **One** loop. Works through one coroutine after another.
- It can switch at every `await` point.
- **Single-threaded.** One blocking call blocks **all** tasks.

---

# `def` vs. `async def` in FastAPI

FastAPI accepts **both** kinds of handler, but runs them very differently:

<v-clicks>

- **`def` handlers** → run in the **AnyIO thread pool** (default: ~40 threads)
- **`async def` handlers** → run **directly on the event loop**

</v-clicks>

<v-click>

| Handler | Runs in | Blocking call inside |
|---------|----------|---------------------|
| `def` | Thread pool (~40 threads) | ✅ ok: blocks only *one* thread |
| `async def` | Event loop (single thread) | ❌ fatal: blocks **all** requests |

</v-click>

<v-click>

> **Rule of thumb:** Only write `async def` if you actually `await` something inside it.

</v-click>

---

# The classic bug

```python {2-3|4|5}
# ✗ Bad: blocks the event loop!
@app.get("/users")
async def list_users():
    r = requests.get("https://api.example.com/users")  # ← SYNC call
    return r.json()
```

- `requests.get()` is **synchronous**
- While requests waits synchronously on the socket, the loop can't do anything else
- **One request blocks all the others** on this worker

---

# Delay server — our artificial I/O

`02-examples/delay_server/`: one endpoint, locally on port 5290:

```
GET  /delay/{seconds}   →  responds after exactly n seconds
```

Why do we use it in the hands-on part and the exercise?

- **Deterministic waiting time**: no flaky benchmarks
- **No real domain needed**: focus on the async mechanism
- **Imitates real-world I/O**: external API, slow DB, partner service
- **Works offline**: no internet, no Docker (httpbin.org also works, via `DELAY_URL`)

> The domain here is **not** notes/todos, it's measurability.

---

# Predict — `def` vs. `async def`

Start both servers, each in its own terminal (from the course folder):

```bash
cd 3-asynchronous-processing-performance-tuning/02-examples/delay_server
uvicorn app:app --port 5290
cd 3-asynchronous-processing-performance-tuning/02-examples/sync_vs_async
uvicorn app:app --port 5200
```

`/blocking` (`def`) and `/bad-async` (`async def`) run **the same** sync code: 3 × `GET /delay/1`, ~3 s each.

**Two clients call `/bad-async` at the same time. How long does client 2 wait?**

&nbsp;&nbsp;**A** ~1 s &nbsp;&nbsp;·&nbsp;&nbsp; **B** ~3 s &nbsp;&nbsp;·&nbsp;&nbsp; **C** ~6 s

<div class="badge badge-predict">🤔 Predict</div>

---

# Your turn — measure it yourself

Third terminal, two requests **at the same time** (Git Bash, macOS, Linux):

```bash
curl -s -w "  %{time_total} s\n" http://127.0.0.1:5200/bad-async & \
curl -s -w "  %{time_total} s\n" http://127.0.0.1:5200/bad-async; wait
```

PowerShell/cmd: `python two_clients.py bad-async` in the `sync_vs_async` folder. Then the same with `blocking`.

<v-click>

| Endpoint | Handler timer `elapsed_s` | Client `time_total` (2nd request) |
|---|---|---|
| `/blocking` (`def`) | 3 s | **3 s** |
| `/bad-async` (`async def`) | 3 s | **6 s** |

> The timer inside the handler does not see the blockage. **Measure from the outside.**

</v-click>

<div class="badge badge-do">✍️ Your turn · 4 min</div>

---

# The fix — use async clients

```python
import httpx

@app.get("/users")
async def list_users():
    async with httpx.AsyncClient() as client:
        r = await client.get("https://api.example.com/users")
    return r.json()
```

- `httpx.AsyncClient` **hands control back to the loop** while it waits for the response
- The context manager closes the connection pool cleanly
- The loop can serve other requests while it waits

---
class: dense
---

# `asyncio.gather` — the lever

**Serial (waiting times add up):**
```python
a = await fetch("a")   # 1.0 s
b = await fetch("b")   # 1.0 s
c = await fetch("c")   # 1.0 s
# total ≈ 3.0 s
```

**Parallel (waiting times overlap):**
```python
a, b, c = await asyncio.gather(
    fetch("a"),
    fetch("b"),
    fetch("c"),
)
# total ≈ 1.0 s  (max, not sum)
```

> The gain only comes when the coroutines are allowed to **wait at the same time**.
> **Python 3.11+:** `asyncio.TaskGroup`, a structured alternative to `gather` with clean cancellation on errors.

---

# `asyncio.gather` — on the timeline

<img src="/img/gather_timeline.png" class="mx-auto" style="max-height: 400px" alt="Serial 3 seconds, with gather 1 second">

---

# Sync ↔ async cheat sheet

| Sync lib | Async alternative | Use |
|----------|-------------------|---------|
| `requests` | `httpx.AsyncClient`, `aiohttp` | HTTP clients |
| `psycopg2` / `sqlite3` | `asyncpg`, `aiosqlite`, `psycopg` 3 (async mode) | DB access |
| `SQLAlchemy` (sync) | `SQLAlchemy` (2.0 async) | ORM |
| `open()` | `aiofiles` | File I/O |
| `time.sleep()` | `asyncio.sleep()` | Delays in tests/throttling |
| `boto3` | `aioboto3` | AWS SDK |
| `redis-py` (sync) | `redis.asyncio` | Redis |

> **Rule:** If an `async def` calls a sync lib, the **whole** event loop blocks. For one-off calls: `run_in_executor`; long term: switch to an async lib.

---

# WSGI (2003 / 2010)

> *Reminder from Ch. 1:* Flask runs on **WSGI**, FastAPI on **ASGI**. Now we look at what's behind that.

**Web Server Gateway Interface**

```python
def application(environ, start_response):
    start_response('200 OK', [('Content-Type', 'text/plain')])
    return [b'Hello, World']
```

- **Synchronous:** one call per request
- **Widely supported:** Gunicorn, uWSGI, Werkzeug
- **No native** WebSocket/HTTP/2/lifespan

**Flask** is a WSGI framework.

---

# ASGI (2017)

## Asynchronous Server Gateway Interface

```python
async def application(scope, receive, send):
    await send({
        'type': 'http.response.start',
        'status': 200,
        'headers': [(b'content-type', b'text/plain')],
    })
    await send({'type': 'http.response.body', 'body': b'Hello'})
```

- **Asynchronous:** `async def`
- **More protocols:** HTTP, WebSockets, lifespan
- **Supported by:** Uvicorn, Hypercorn, Daphne

**FastAPI** is an ASGI framework (built on Starlette).

---

# Can Flask do async now?

Since **Flask 2.0**: `async def view` functions are **possible**.

```python
@app.get("/hello")
async def hello():
    return {"msg": "hello"}
```

But:
- Runs under **WSGI**: the event loop starts **per request**
- No event loop sharing between requests
- **No** performance gain under high concurrency

> If you want real async: **FastAPI** (native ASGI).

---

# When does async really help?

**Great for:**
- ✅ Many parallel **I/O operations**
- ✅ External API calls, DB, file I/O
- ✅ WebSockets, server-sent events
- ✅ High concurrency (e.g. 10k idle connections)

**Not helpful for:**
- ❌ **CPU**-bound load (image processing, ML, crypto)
- ❌ Single, sequential calls
- ❌ Legacy libraries that block synchronously

---

# CPU-bound: what now?

```python
import asyncio
from concurrent.futures import ProcessPoolExecutor

pool = ProcessPoolExecutor()  # once per process, not per request!

@app.get("/process-image")
async def process_image(path: str):
    loop = asyncio.get_running_loop()
    result = await loop.run_in_executor(pool, heavy_cpu_task, path)
    return {"result": result}
```

- Offload heavy work to the **process pool**
- Pool at **module level** (or in the lifespan): creating/destroying it per request is expensive
- The event loop stays free
- For I/O hybrids: `ThreadPoolExecutor` is often enough

---

# Sync call unavoidable? `run_in_executor`

When you have to call a **legacy lib without async support**:

```python
import asyncio

@app.get("/report")
async def report(customer_id: int):
    loop = asyncio.get_running_loop()
    # sync I/O lib → default thread pool, event loop stays free
    data = await loop.run_in_executor(None, legacy_crm.fetch_report, customer_id)
    return data
```

| Executor | Used for |
|----------|-------|
| `None` (default thread pool) | Sync **I/O** legacy libs (`requests`, `psycopg2`) |
| `ThreadPoolExecutor` | Many concurrent sync I/O calls (your own pool size) |
| `ProcessPoolExecutor` | **CPU**-heavy (bypasses the GIL), see the "CPU-bound" slide |

---

# Long-lived connections — where async shines

Where async is the **only** sensible way:

**WebSockets — bidirectional:**
```python
@app.websocket("/ws/chat")
async def chat(ws: WebSocket, name: str = "anonymous"):
    await room.join(ws)
    try:
        while True:
            msg = await ws.receive_text()      # waits, blocks nothing
            await room.broadcast(f"{name}: {msg}")
    except WebSocketDisconnect:
        room.leave(ws)                         # tab closed → clean up
```

Try it: in `02-examples/live_connections/` start `uvicorn fastapi_app:app --port 5202`,
open `http://127.0.0.1:5202/` in **two** tabs, type in one

<div class="badge badge-do">✍️ Your turn · 4 min</div>

---

# Long-lived connections — where async shines

**Server-sent events (SSE) — server → client:**
```python
from fastapi.sse import EventSourceResponse   # built in since FastAPI 0.135

@app.get("/events", response_class=EventSourceResponse)
async def events() -> AsyncIterator[Tick]:
    for n in range(1, 11):
        yield Tick(n=n, time=now())     # each yield = one event "data: {...}"
        await asyncio.sleep(1)
```

In the browser: `new EventSource("/events")`, reconnects automatically.

---

# Streaming — large responses piece by piece

Not every long response is an event stream. An export with a million rows:

```python
@app.get("/export.csv")
async def export_csv() -> StreamingResponse:
    async def generate():
        yield "id,value\n"
        for i in range(1_000_000):
            yield f"{i},{i * i}\n"
    return StreamingResponse(generate(), media_type="text/csv")
```

- Memory stays small, and the client gets the first bytes immediately
- Flask can do this too: `Response(generator())`, but **one thread per open download**

---

# Long-lived connections — why ASGI?

**Sync framework** (Flask, default):
1 connection = 1 blocked worker

- 10k WebSocket clients → 10k threads/processes
- RAM usage: ~**GB**
- Practical connection limit around 1–2k

**Async framework** (FastAPI / ASGI):
10k open connections in **one** worker

- Only **waiting** coroutines, almost free
- RAM usage: ~**MB**
- Scales up to the server's **file descriptor / RAM limit**

---

# Long-lived connections — why ASGI?

| Use case | Recommendation |
|----------------|------------|
| Chat, collaboration | ASGI + WebSockets |
| Live dashboard, notifications | ASGI + SSE |
| Server push to mobile clients | ASGI + SSE or a push service |
| Classic request/response | WSGI is enough |

> **Rule of thumb:** If connections stay open longer than one HTTP round trip, you need ASGI.

---
class: denser
---

# Background tasks in FastAPI

For **short**, *fire-and-forget* jobs after the response:

```python
from fastapi import BackgroundTasks

def send_welcome_email(email: str):
    # ... SMTP stuff
    pass

@app.post("/users")
async def create_user(user: UserIn, tasks: BackgroundTasks):
    new_user = await create(user)
    tasks.add_task(send_welcome_email, user.email)
    return new_user
```

- Runs **after** the response
- No retry, no persistence
- Lost on a crash

Demo: `02-examples/background_tasks/` · important jobs → **task queue** (Celery, RQ, arq), see annex

---

# Server landscape

| Server | Type | Used for |
|--------|-----|-------|
| **Werkzeug dev** | WSGI | local development |
| **Gunicorn** | WSGI | prod master for Flask, also hosts ASGI workers (`uvicorn-worker`) |
| **Uvicorn** | ASGI | FastAPI (standard), manages workers itself (`--workers N`) |
| **Hypercorn** | ASGI | HTTP/2, HTTP/3 |
| **uWSGI** | WSGI | classic; rarely chosen for new projects today |

---

# Production setup (FastAPI)

**Modern default — Uvicorn manages the workers itself:**

```bash
uvicorn app.main:app --workers 4 --host 0.0.0.0 --port 8000
```

**Alternative — Gunicorn as process master (restarts dead workers):**

```bash
gunicorn app.main:app \
  --workers 4 \
  --worker-class uvicorn_worker.UvicornWorker \
  --bind 0.0.0.0:8000
```

- needs the **separate package** `uvicorn-worker` (`pip install uvicorn-worker`)
- ⚠️ the old `uvicorn.workers.UvicornWorker` (in the uvicorn package) is **deprecated**

> Rule of thumb: `workers = 2 × cores + 1` for **sync** workers · `≈ cores` for **CPU-heavy** and **async**

---

# Anti-patterns

<v-clicks>

- ❌ `requests.get` in `async def` → event loop stalls
- ❌ `time.sleep()` in `async def` → event loop stalls
- ❌ Forgetting `await` → coroutine object instead of a value (`RuntimeWarning: coroutine '…' was never awaited`)
- ❌ Making everything async even though nothing async is called → just overhead
- ❌ Sequential `await a; await b` instead of `gather(a, b)` → no speedup
- ❌ Celery as a fire-and-forget replacement for BackgroundTasks (overkill)

</v-clicks>

---

# Key takeaways

- **Async ≠ faster per se**: only with I/O waits
- `async def` + `await` + event loop = the basic concepts
- **Never** put blocking calls in `async def`
- **WSGI** (Flask) vs. **ASGI** (FastAPI)
- **Background tasks** for short jobs, **queues** for important ones
- Production: **`uvicorn --workers N`** (or Gunicorn + the `uvicorn-worker` package)

---

# Exercise — 18 minutes

See `03-exercises/ch03_exercise.md` (with tips to expand), starter in `03-exercises/my_fetch/`:

Three FastAPI endpoints:
- `GET /sync-serial`: sync handler, three `httpx.Client` calls in series *(done in the starter)*
- `GET /async-serial`: async handler, three `await client.get()` **in series**
- `GET /async-parallel`: async handler, three calls **in parallel** via `asyncio.gather`

**Task:**
1. Add the two async endpoints
2. Measure the response times with `curl -w "%{time_total}"` (the delay server on 5290 must be running)
3. Explain **why** `/async-serial` is NOT faster

---
layout: section
---

# 🎁 Annex — Queues, Flask in production, debugging

*If there is time left after the exercise, otherwise for reading later.*

---

# Task queues

## When the job matters.

```python
# tasks.py  — Celery worker
from celery import Celery

app = Celery("api", broker="redis://localhost:6379/0")

@app.task
def send_welcome_email(email: str):
    ...
```

```python
# routers.py — producer
from .tasks import send_welcome_email

@app.post("/users")
def create_user(user: UserIn):
    new_user = create(user)
    send_welcome_email.delay(user.email)   # enqueued
    return new_user
```

---

# Queue comparison

| Lib | Broker | Retries | Scheduling | Complexity |
|-----|--------|---------|------------|------------|
| **Celery** | Redis, RabbitMQ, … | ✅ | Beat (cron-like) | high |
| **RQ** | Redis only | ✅ | via rq-scheduler | low |
| **Dramatiq** | Redis, RabbitMQ | ✅ | via periodic tasks | medium |
| **arq** | Redis | ✅ | ✅ | medium (async-first) |

**Rule of thumb:**
- Simple → RQ
- Company-wide → Celery
- Pure async stack → arq

---

# Production setup (Flask)

```bash
gunicorn app:app \
  --workers 8 \
  --threads 4 \
  --bind 0.0.0.0:8000 \
  --timeout 30
```

- Classic **sync setup**
- **Threads per worker** help with I/O wait
- Alternative: `gevent` / `eventlet` workers for "pseudo-async"

---

# Debugging tips

- **Unexpected coroutine objects in the log?** → forgot `await`
- **Hanging requests?** → possibly blocking I/O in async code
- **`RuntimeError: Event loop is closed`?** → concurrency not shut down cleanly
- **Profiler:** `py-spy top --pid <pid>` shows what the loop is doing

> Async code is powerful, but **harder to debug**. More logs, more traces.

---
layout: end
---

# Next up: Chapter 4

## Practical REST API development

> _"Enough theory. Now we build."_
