---
layout: cover
title: "Ch07 — Benchmarking & Scaling"
controls: false
fonts:
  sans: Lato
  mono: JetBrains Mono
  weights: '300,400,700,900'
---

# Benchmarking & Scaling

**Modern Python APIs — Day 2, Chapter 7**

---

# Why benchmark?

Without numbers, you decide by gut feeling.

- "Is FastAPI really faster than Flask?" → measure.
- "Are 4 workers enough?" → measure.
- "Can the DB handle 500 rps?" → measure.

> **"If you can't measure it, you can't improve it."**
>
> — often attributed to **Peter Drucker** (not clearly documented);
> frequently also quoted as *"What gets measured, gets managed"*.

---

# Three kinds of tests

| Type | Duration | Question |
|-----|-------|-------|
| **Micro-benchmark** | Seconds | How fast is *this one endpoint* in isolation? |
| **Load test** | Minutes | Does the app hold up *under normal load*? |
| **Soak test** | Hours | Are there memory leaks, connection leaks, queue backlogs? |

Stress test = load test until collapse.
Spike test = sudden jump in load, then back to normal.

---

# Metrics that matter

- **Requests per second (rps)** — throughput
- **Latency p50** — the typical user
- **Latency p95** — 1 in 20 users
- **Latency p99** — slow users (support tickets)
- **Error rate** — 4xx? 5xx?

> **The average is dangerous:**
> 98 requests at 10 ms + 2 requests at 10 s ⇒ avg ≈ 210 ms, p99 = 10 s.

---

# Why p99 instead of the average?

<img src="/img/latency_percentiles.png" class="mx-auto" style="max-height: 400px" alt="Histogram: p50 40 ms, average 74 ms, p99 over 1 s">

---

# Tool landscape

| Tool | Strength | Sweet spot |
|------|--------|------------|
| **ab** (Apache Bench) | installed in 5 min | smoke test |
| **wrk** | very fast, written in C | micro-benchmark |
| **Locust** | Python, scenarios | realistic user flows |
| **k6** | JS, cloud-native | CI-integrated |

Rule of thumb:

- Quick demo → `ab`
- Scenario with login/logout → Locust
- Regression test in the pipeline → k6

---

# ab — Apache Bench

```bash
ab -n 1000 -c 50 -k http://127.0.0.1:5602/hello
```

- `-n` total requests
- `-c` concurrency
- `-k` keep-alive (makes a ~3× difference, often forgotten!)

Output (shortened):

```
Requests per second:    4821.33 [#/sec] (mean)
Time per request:       10.370 [ms] (mean)
50%     9
95%    14
99%    22
```

---

# Locust — scenarios in Python

```python {1|3-4|6-8|10-12}
from locust import HttpUser, task, between

class NotesUser(HttpUser):
    wait_time = between(0.5, 2.0)

    @task(3)
    def list_notes(self):
        self.client.get("/notes")

    @task(1)
    def create_note(self):
        self.client.post("/notes", json={"title": "x", "body": "y"})
```

```bash
locust -f locustfile.py --host=http://127.0.0.1:5600
# Web UI: http://localhost:8089
```

---

# k6 — load profiles in JS

```js
import http from 'k6/http';
import { sleep, check } from 'k6';

export const options = {
  stages: [
    { duration: '30s', target: 50 },
    { duration: '1m',  target: 50 },
    { duration: '10s', target: 0 },
  ],
};

export default function () {
  const r = http.get('http://127.0.0.1:5600/notes');
  check(r, { 'status 200': (r) => r.status === 200 });
  sleep(1);
}
```

---

# Live demo: Flask vs. FastAPI

Same endpoint, same hardware:

```
GET /hello       → JSON {"msg":"hi"}
GET /slow-io     → wait 1 s (asyncio.sleep / time.sleep)
GET /slow-cpu    → sha256 × 300_000
```

**Estimate before the video:** by what factor is FastAPI faster on each
endpoint? ×1, ×2 or ×10? Write down your three numbers.

<v-click>

**Result:**

- `/hello`: FastAPI slightly ahead (~10–20% depending on setup)
- `/slow-io`: FastAPI **clearly** ahead, if async is done correctly
- `/slow-cpu`: both similarly bad, both CPU-bound

</v-click>

<div class="badge badge-predict">🤔 Predict</div>

---
layout: two-cols-header
class: denser
---

# Demo — the hardware caveat

> **⚠ Important:** All numbers come from a **dev setup** (M1/M2 MacBook, SQLite). In production on Linux + Postgres the numbers look **very** different.

::left::

**What you can take away:**

- ✅ **Ratios** between sync/async: stay representative
- ✅ **Direction of the effect** of a change (faster / slower)
- ❌ **Absolute values**: only for orientation, never as an SLA promise

> **Rule:** Measure **variance** first. If a run fluctuates by 20%, 10% differences are **noise**, not signal.

::right::

**Common interpretation mistakes:**

- Dev laptop numbers for prod capacity planning
- One run instead of several, so variance is overlooked
- Forgetting the warm-up (JIT, caches)
- Background processes (browser, Docker, Spotify)
- Client + server on the **same** machine

---
layout: two-cols-header
class: denser
---

# Worker processes in production

::left::

## FastAPI — uvicorn with workers

```bash
uvicorn app.main:app \
  --workers 4 \
  --host 0.0.0.0 --port 5600
```

- **Workers** = separate OS processes (bypass the GIL)
- One event loop per worker
- Gunicorn variant: `-k uvicorn_worker.UvicornWorker` (package `uvicorn-worker`); the old class `uvicorn.workers.UvicornWorker` is **deprecated**
- Rule of thumb for **sync** workers: `2 × CPU + 1`
- Rule of thumb for **async** workers: `≈ CPU cores` (the loop already parallelises I/O)

::right::

## Flask — sync or threaded

```bash
gunicorn app:app \
  --workers 4 \
  --threads 2 \
  --bind 0.0.0.0:5600
```

- Default worker: **sync**, 1 request per process
- `--threads N` → N threads per process (I/O wait)
- Alternative: `gevent` (pseudo-async); `eventlet` is in maintenance mode and **no longer recommended**

**Rule of thumb:**

- Flask scales via **processes (× threads)**
- FastAPI scales via **processes × event loop**

---

# Your turn: measure a baseline

Copy and start the Notes API (terminal 1, course folder):

```bash
cp -r 6-focus-on-testability-and-extensibility/04-solutions/ch06_solution \
      7-benchmarking-and-scaling-scenarios/03-exercises/notes_api
cd 7-benchmarking-and-scaling-scenarios/03-exercises/notes_api
uvicorn app.main:app --port 5600
```

20 users without pauses on `GET /notes` (terminal 2, course folder):

```bash
locust -f 7-benchmarking-and-scaling-scenarios/03-exercises/locustfile_baseline.py \
  --host=http://127.0.0.1:5600 \
  --users 20 --spawn-rate 20 --run-time 20s --headless --only-summary
```

From `Aggregated`, write down: req/s, p50, p95, p99, failures. This is task 1 of the exercise.

<div class="badge badge-do">✍️ Your turn · 8 min</div>

---

# When do more workers achieve *nothing*?

- Endpoint is **CPU-bound** → more than the number of CPU cores hurts (context switching)
- A shared resource is the bottleneck (DB pool, external service)
- The app serialises internally (global lock, singleton cache)
- Too little memory → swap → death

**Rule**: profile first, then scale.
More workers won't rescue an inefficient DB query.

---

# Utilisation vs. response time

<img src="/img/utilization_latency.png" class="mx-auto" style="max-height: 400px" alt="Response time rises steeply above 80 percent utilisation">

---
class: dense
---

# Scaling horizontally — architecture

One process isn't enough? → more processes. One machine isn't enough? → more machines.

```mermaid
flowchart LR
    C[Clients] --> LB[Nginx<br/>load balancer]
    LB --> A1[app-1<br/>:8000]
    LB --> A2[app-2<br/>:8000]
    LB --> A3[app-3<br/>:8000]
    A1 --> DB[(Postgres)]
    A2 --> DB
    A3 --> DB
    style LB fill:#e3f2fd,stroke:#1976d2
    style DB fill:#f3e5f5,stroke:#7b1fa2
```

> **Prerequisite:** all app instances are **identical** and **interchangeable**.

---

# Scaling horizontally — Docker Compose (1/2)

```yaml
services:
  app:
    build: .
    deploy:
      replicas: 4
    environment:
      DATABASE_URL: postgresql://app:dev@db/app
      REDIS_URL: redis://redis:6379
  nginx:
    image: nginx
    ports: ["80:80"]
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
    depends_on: [app]
```

- **`replicas: 4`** → 4 app containers, automatically behind Nginx

---

# Scaling horizontally — Docker Compose (2/2)

```yaml
# services: (continued)
  redis:
    image: redis:7-alpine
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: app
      POSTGRES_USER: app
      POSTGRES_PASSWORD: dev
```

- **Redis & DB as shared state**, not duplicated on the app instances
- Production: instead of Docker Compose → **Kubernetes Deployment + Service**

---
class: dense
---

# Stateless = scalable

**What goes wrong without statelessness?** A user logs in on `app-1`, the session lives
in the RAM of `app-1`. On the next request the load balancer sends them to `app-2`:
"not logged in". Scaling broken.

**Prerequisite for horizontal scaling: get everything out of the process.**

| What | Wrong (local) | Right (external) |
|---|---|---|
| Sessions | RAM, local pickle | **Redis** or **JWT** |
| Cache | `functools.lru_cache` | **Redis** / Memcached |
| File uploads | `/tmp/uploads/` | **S3** / object storage |
| Background jobs | threading | **Celery** + Redis queue |
| Counters, rate limiters | Python dict | **Redis** with TTL |

> **Rule of thumb:** If `app-2` can't give `app-1`'s answer on its own, it isn't stateless.

---

# Load balancer

**What?** A component in front of the app instances that distributes requests: Nginx, HAProxy,
AWS ALB, GCP Load Balancer, Kubernetes Service.

**Three distribution strategies:**

| Strategy | When to use | Risk |
|---|---|---|
| **Round-robin** (default) | Endpoints that are evenly fast | Long requests pile up on one worker |
| **Least-connections** | Requests vary in length | slightly higher overhead per request (connection tracking) |
| **IP hash / sticky** | Sessions held locally in the worker (anti-pattern!) | kills elastic scaling |

---

# Load balancer

**Nginx example:**

```
upstream api {
  least_conn;
  server app-1:8000;
  server app-2:8000;
  server app-3:8000;
}
```

> **Rule of thumb:** Avoid sticky sessions: if a worker dies, all its users are offline. Instead: keep sessions external (Redis/JWT) → round-robin or least-connections works without issues.

---

# Health checks: liveness vs. readiness

| Probe | Question | Effect on failure |
|-------|-------|-------------|
| **Liveness** | Is the process still alive? | Kubernetes kills the pod |
| **Readiness** | Can it accept traffic? | LB removes the pod |

**Classic mistake:** liveness queries the DB → a DB outage kills all pods.

Your `/healthz` from the chapter 1 exercise was a liveness check.

```python
@app.get("/livez")
def livez(): return {"ok": True}

@app.get("/readyz")
def readyz(db = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"ok": True}
```

---

# Exercise: 22 minutes

Your copy in `03-exercises/notes_api/` is already running (task 1). See `03-exercises/ch07_exercise.md`:

2. **Vary the workers:** interpret the sample table (variant A) or measure `--workers 4` yourself (variant B)
3. **Locust scenario:** `locustfile.py` with a seed, 5:1 weighting and think time, compared with the baseline
4. **Health checks:** `/livez` and `/readyz` in your copy

**Stretch goal (at home):** task 5, Docker Compose with Nginx from 3 to 5 replicas while it runs

<div class="badge badge-thread">🧵 Notes API · step 3</div>
<div class="badge badge-do">✍️ Your turn · 22 min</div>

---

# Recap — benchmark checklist

1. Warm-up phase (discard the first 10–30 s)
2. Only compare runs from the **same** machine and the **same** setup
3. p95 / p99 instead of the average
4. Check the error rate: 0% or the benchmark is worthless
5. Several runs, pay attention to variance
6. Before the run: close other processes, fix the CPU governor
7. Commit results with the commit SHA (regression tracking)
8. Watch out for **coordinated omission**: closed-loop tools (ab, Locust, k6 default) underestimate tail latency, so use an open model (k6 `constant-arrival-rate`)

---
layout: section
---

# 🎁 Annex — Bonus topics

*Only if there is time left at the end of the core part, or for self-study
after the course:* autoscaling, DB connection pool, connection explosion,
uvloop, py-spy.

---

# Autoscaling (short outlook)

**Idea:** Instead of a fixed number of replicas, the platform reacts to load: more traffic = more pods, less traffic = fewer pods.

**Kubernetes — HPA** (Horizontal Pod Autoscaler):

- Scales the replicas of a Deployment
- Trigger: CPU utilisation, memory, or a custom metric (rps from Prometheus, queue depth, …)
- Example: "at 70% CPU, scale from 3 to 20 pods"

---

# Autoscaling (short outlook)

**Idea:** Instead of a fixed number of replicas, the platform reacts to load: more traffic = more pods, less traffic = fewer pods.

**Cloud platforms:**

- **AWS ECS / Fargate**: target tracking on CPU/memory
- **GCP Cloud Run**: scales from **0** to N (cold start on infrequent requests)
- **Azure Container Apps**: event-triggered (KEDA), e.g. "one pod per queue message"

> **Prerequisites:**
> - **Stateless** (see slide "Stateless = scalable"), otherwise sessions get lost when scaling
> - **Fast startup** (< 5 s), otherwise the app lags behind the next load spike when scaling

---

# DB connection pool — the real limit

More app processes achieve **nothing** if they're all waiting on the same DB.

```python
from sqlalchemy import create_engine

engine = create_engine(
    "postgresql://...",
    pool_size=10,           # Persistent connections per process
    max_overflow=10,        # Extra for short periods (during load spikes)
    pool_pre_ping=True,     # Detect stale connections
    pool_recycle=1800,      # Renew every 30 min
)
```

---

# DB connection pool — the real limit

| Parameter | Meaning |
|-----------|-----------|
| `pool_size` | Connections kept open permanently per process |
| `max_overflow` | Additional connections during spikes (temporary) |
| `pool_pre_ping` | Check before each use whether the connection is still alive |
| `pool_recycle` | Renew a connection after N seconds (vs. DB timeouts) |

---

# Connection explosion — the maths

**Scenario:** 10 replicas × 4 workers × `pool_size=10` → **400** open connections.

| Factor | Value | Total |
|--------|------|-------|
| Replicas (pods) | 10 | — |
| Gunicorn workers per pod | × 4 | — |
| `pool_size` per worker | × 10 | **400** |
| `max_overflow` during load spikes | + 10 per worker | **800** |

**Postgres default:** `max_connections = 100` → **limit blown**.

---

# Connection explosion — the maths

**Solutions:**

- **PgBouncer** / **Pgpool** as a connection pooler in front of the DB → hundreds of app connections are bundled onto a few DB connections
- **Reduce** `pool_size` (2–5 per worker is often enough)
- Raise `max_connections` in Postgres (costs RAM: ~10 MB per connection)

> **Rule:** `replicas × workers × (pool_size + max_overflow) ≤ DB max_connections − reserve`.

---

# Async performance tuning

**uvloop**: drop-in replacement for asyncio's default loop.

```bash
# already in the course venv: uvicorn[standard] brings uvloop (not on Windows)
```

```bash
uvicorn app:app --loop uvloop --http httptools
```

- **~30–50% faster** for I/O-intensive workloads
- Linux/macOS only (no Windows)
- Free speed, no code change

**httptools**: C parser for HTTP, also a drop-in.

> Uvicorn installs both automatically with `pip install "uvicorn[standard]"`.

---
class: denser
---

# Profiling under load — py-spy

The profiler that looks into a running process **without code changes**:

```bash
# optional, not in requirements.txt: pip install py-spy
# Live top (like `top`, but for Python functions)
# macOS: sudo required (py-spy attaches to other processes)
sudo py-spy top --pid $(pgrep -f 'uvicorn.*app' | head -1)

# 30-second flame graph
py-spy record -o flame.svg --pid <PID> --duration 30

# Open the flame graph directly in the browser
open flame.svg
```

- `pgrep` returns **several PIDs** (master + workers): `head -1` takes the master; for a specific worker, pick the PID from `ps`
- **Sampling profiler**, negligible overhead
- Also works in **production** (use with care)
- Shows *where the time is really spent*, not where you suspect it is

> **Measure** first, then optimise: flame graph before refactoring.

---
layout: end
---

# Next up: Chapter 8

## Best practices for production

Logging, metrics, tracing, auth, CI/CD. A 15-minute break first.

