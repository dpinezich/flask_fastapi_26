# Exercise — Chapter 7: Benchmarking & scaling

**Duration:** task 1 about 8 minutes during the slides, tasks 2–4 about 22 minutes (core)

## Goal

You benchmark your Notes API, interpret p95/p99 and vary the
number of workers to find the sweet spot.

> **Time budget:** you already do task 1 during the slides (slide "Your turn:
> measure a baseline"). The exercise then covers tasks 2–4 (for task 2,
> variant A, interpreting the sample values, is the default). Task 5
> (Docker scaling) is a **stretch goal** for at home.

> All commands start in the course folder (`flask-fastapi-en-<version>/`) with the course venv
> active. Locust, uvicorn and gunicorn are included; you don't install anything extra.

## Prerequisites

- Your Notes API from chapter 6. If you kept building on `6-…/03-exercises/starter/`
  there, use your own version, otherwise the sample solution `6-…/04-solutions/ch06_solution/`.
  You work in a copy, so chapter 6 stays unchanged.
- `locust`: included in the course venv, runs on Windows, macOS and Linux.
- Optional `ab` (Apache Bench): preinstalled on macOS, on Linux/WSL
  `sudo apt install apache2-utils`. You don't need it on Windows.

## Task 1 (core, during the slides) — Baseline with Locust

Create the copy and start the app single-process (terminal 1):

```bash
cp -r 6-focus-on-testability-and-extensibility/04-solutions/ch06_solution \
      7-benchmarking-and-scaling-scenarios/03-exercises/notes_api
cd 7-benchmarking-and-scaling-scenarios/03-exercises/notes_api
uvicorn app.main:app --port 5600
```

With your own version instead of the sample solution: replace `04-solutions/ch06_solution`
with `03-exercises/starter` in the `cp` command. In PowerShell, instead of `cp -r`:
`Copy-Item -Recurse <source> <target>`.

Measure (terminal 2, course folder). `locustfile_baseline.py` is ready in the exercise
folder: 20 users without think time, only `GET /notes`.

```bash
locust -f 7-benchmarking-and-scaling-scenarios/03-exercises/locustfile_baseline.py \
  --host=http://127.0.0.1:5600 \
  --users 20 --spawn-rate 20 --run-time 20s --headless --only-summary
```

From the `Aggregated` row, write down: req/s, 50%, 95%, 99% and the error rate
(`# fails`).

> ℹ️ **Why `127.0.0.1`?** Use the IP, not `localhost`. Some tools resolve
> `localhost` as IPv6 (`::1`), but uvicorn binds to IPv4 by default.

> ℹ️ **Optionally with `ab`** (macOS/Linux): `ab -n 500 -c 20 -k http://127.0.0.1:5600/notes`.
> `ab` is written in C and generates more load than Locust, so its rps are higher.

> ℹ️ **Notes limit:** the chapter 6 solution caps the number of notes via the
> environment variable `MAX_NOTES` (the default is high enough for this exercise). If
> `POST /notes` still answers `422 note limit reached`, restart the app with
> `MAX_NOTES=1000000 uvicorn app.main:app --port 5600`.

## Task 2 (core) — Vary the workers

> ⏱ **Note on timing:** four measurement runs blow the exercise budget.
> Pick one of the variants:
>
> - **Variant A (quick, recommended):** use the **sample table** below and answer
>   the question based on these values. You don't need to start the worker
>   variants yourself.
> - **Variant B (your own hardware):** restart the app with `--workers 4` and
>   measure with the same Locust command as in task 1. Compare with your baseline.

```bash
uvicorn app.main:app --workers 4 --port 5600
```

> **State per worker:** the notes live in the process's memory. With
> `--workers 4`, every worker has its own list: a `GET /notes` only shows the
> notes of the worker that happens to serve the request.

> **Gunicorn variant** (if you need a process manager, Linux/macOS only):
> `gunicorn app.main:app -k uvicorn_worker.UvicornWorker --workers 4 --bind 127.0.0.1:5600`.
> The `uvicorn-worker` package is included in the course venv,
> the old class `uvicorn.workers.UvicornWorker` is **deprecated**.

**Sample values** (MacBook Pro M2, 4 P-cores + 4 E-cores, FastAPI Notes,
`ab -n 500 -c 20 -k`):

| Workers | rps   | p95 (ms) | p99 (ms) |
|---------|-------|----------|----------|
| 1       | 1,850 |       14 |       22 |
| 2       | 3,450 |        9 |       17 |
| 4       | 6,100 |        7 |       13 |
| 8       | 6,600 |        9 |       18 |

The sample values come from `ab`. Locust gives different absolute values,
so compare ratios (factor from 1 → 4 workers), not the numbers themselves.

**Your own values** (if variant B):

| Workers | rps | p95 | p99 |
|---------|-----|-----|-----|
| 1       |     |     |     |
| 4       |     |     |     |

**Question:** At what number of workers does the rps level off? Why?

<details>
<summary>💡 Tip 1</summary>

How many CPU cores does the sample machine have, and how many of them are fast
performance cores? Your own number: `python -c "import os; print(os.cpu_count())"`.

</details>

<details>
<summary>💡 Tip 2</summary>

Each worker is a separate process and needs a core of its own. Once all fast cores are
busy, additional workers share the same cores (context switching), and the load
generator runs on the same machine as well.

</details>

## Task 3 (core) — Locust scenario

Write a `locustfile.py` at
`7-benchmarking-and-scaling-scenarios/03-exercises/locustfile.py` that

- runs `list_notes` 5× more often than `create_note`
- seeds a note before starting (`on_start`)
- uses `wait_time = between(0.5, 2)`

Let it run for 1 minute with 50 users (the app runs with one worker again):

```bash
locust -f 7-benchmarking-and-scaling-scenarios/03-exercises/locustfile.py \
  --host=http://127.0.0.1:5600 \
  --users 50 --spawn-rate 10 --run-time 1m --headless --csv=results
```

**Question:** How do rps and p95 of this scenario compare with your baseline from
task 1? What causes the difference?

<details>
<summary>💡 Tip 1</summary>

The template is the slide "Locust — scenarios in Python". The weighting goes in the
decorator: `@task(5)` and `@task(1)`. `on_start` runs once per simulated user.

</details>

<details>
<summary>💡 Tip 2</summary>

```python
from locust import HttpUser, between, task


class NotesUser(HttpUser):
    wait_time = between(0.5, 2)

    def on_start(self):
        self.client.post("/notes", json={"title": "seed", "body": "..."})

    @task(5)
    def list_notes(self):
        ...  # GET /notes

    @task(1)
    def create_note(self):
        ...  # POST /notes
```

</details>

## Task 4 (core) — Health checks

Add two endpoints to your copy (`03-exercises/notes_api/app/main.py`, inside
`create_app`):

- `GET /livez` → always `{"ok": true}`
- `GET /readyz` → checks the DB (e.g. `SELECT 1`)

If there's no DB: simulate a counter in `readyz` that returns `503` once every 10
requests. (The counter applies per worker process: with `--workers 4`, every worker
counts on its own.)

Check: `curl -i 127.0.0.1:5600/livez` and ten times `curl -s -o /dev/null -w "%{http_code}\n" 127.0.0.1:5600/readyz`.

**Question:** Why must `livez` *never* check the DB?

<details>
<summary>💡 Tip 1</summary>

The Notes API from chapter 6 has no database, so take the counter variant.
A counter across all requests works with `itertools.count()` at module level.

</details>

<details>
<summary>💡 Tip 2</summary>

```python
from itertools import count

from fastapi import HTTPException

_counter = count()

# inside create_app():
    @app.get("/livez")
    def livez():
        return {"ok": True}

    @app.get("/readyz")
    def readyz():
        n = next(_counter)
        if n and n % 10 == 0:
            raise HTTPException(503, "dependency flaky")
        return {"ok": True}
```

</details>

## Task 5 (stretch goal) — Docker Compose scaling

Start the template from `02-examples/docker_scale/` (it already runs 3 replicas
behind Nginx on port 5610):

```bash
cd 7-benchmarking-and-scaling-scenarios/02-examples/docker_scale
docker compose up -d --build
```

Then scale to 5 replicas **while it runs**, without restarting Nginx:

```bash
docker compose up -d --scale app=5 --no-recreate
```

Wait 10 s and check that 5 different containers now answer:

```bash
for i in {1..20}; do curl -s 127.0.0.1:5610/hello | jq -r .served_by; done | sort | uniq -c
```

**Extra question:** Which lines in `nginx.conf` make sure the new containers get
traffic? What happens without them? Clean up with `docker compose down`.

## What to hand in

- Table from tasks 1 and 2
- `locustfile.py` from task 3
- Code diff for task 4
- Short answer (2–3 sentences each) to the three **questions**
