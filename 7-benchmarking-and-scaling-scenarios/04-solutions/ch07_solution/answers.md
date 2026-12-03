# Chapter 7 — Sample solution: answers

## Task 2 — Example measurements

On a MacBook Pro M2 (4 P-cores + 4 E-cores), 127.0.0.1, in-memory repo,
`ab -n 500 -c 20 -k`:

| Workers | rps    | p95     | p99     |
|---------|--------|---------|---------|
| 1       | 1,850  | 14 ms   | 22 ms   |
| 2       | 3,450  | 9 ms    | 17 ms   |
| 4       | 6,100  | 7 ms    | 13 ms   |
| 8       | 6,600  | 9 ms    | 18 ms   |

**Question: At what number of workers does the rps level off? Why?**

From ~4 workers, matching the number of performance cores, we
reach the plateau. Additional workers don't add any more CPU time because the
cores are already saturated. 8 workers even get partly slower
because of context switching and poorer CPU cache locality (the E-cores
deliver considerably less throughput than the P-cores).

The rule of thumb `2·CPU+1` applies to **sync workers** with mixed I/O+CPU loads;
**async workers** (uvicorn) already parallelise I/O in the event loop and
should stay closer to `≈ CPU cores`. Pure CPU loads likewise `≤ CPU`.

## Task 3 — Scenario vs. baseline

**Question: How do rps and p95 of the scenario compare with the baseline from task 1?**

Check measurement on 01.12.2026 (MacBook Pro M1 Pro, one worker, 20 s each): baseline
`locustfile_baseline.py` with 20 users without think time around 2,300–3,700 rps, p95
7–11 ms; scenario with 50 users and think time around 40 rps, p95 14 ms.

- **rps:** the scenario only reaches a fraction, because the users spend most of their
  time waiting. 50 users with an average pause of 1.25 s produce at most about 40
  requests per second. So the rps figure describes the load model, not the capacity
  of the API.
- **p95:** in the same order of magnitude. In the baseline, requests wait in the
  queue of the fully loaded server; in the scenario the server is mostly idle, but the
  list grows with every `create_note`, and `GET /notes` gets slower minute by minute
  (see the measurement artefact below).
- Locust runs on the same machine and needs CPU itself. `ab` (written in C) generates
  more load, which is why the sample values in task 2 are higher.

**Takeaway:** a scenario with think time answers "How does the API feel for 50 real
users?", the baseline without pauses "How much can it handle at most?". Always state
the load model with either number.

> **Measurement artefact, p95 drift:** the chapter 6 solution no longer has a
> notes limit you would hit in practice (`MAX_NOTES` via an environment variable,
> high default), so every `create_note` returns `201` and the error rate stays at 0%.
> Instead, the in-memory repo grows during the run with every `create_note`:
> `GET /notes` serialises a steadily growing list, so the p95 of `GET /notes` slowly
> rises over the run. This is not a server problem but an artefact of the test
> design. In real benchmarks: reset the data before each run (restart the app) and
> compare several runs.
>
> **State per worker:** if the API runs with `--workers 4`, every worker has its own
> list. The notes are spread across four lists, `GET /notes` returns a different
> number of entries depending on the worker, and a `GET /notes/{id}` can return `404`
> on another worker. For measurements that doesn't matter, for correctness it does:
> shared state belongs in a DB or Redis (see the slide "Stateless = scalable").

## Task 4 — Why never the DB in /livez?

If `/livez` checks the database and the database goes down:

1. All pods report "not alive"
2. Kubernetes/Docker kills **all** pods in parallel
3. Even when the DB comes back, there are no pods left to take
   traffic
4. Cold-start cascade, the outage gets longer

`/livez` may **only** fail if the Python process itself is broken
(deadlock, OOM fallback). `/readyz` is allowed to fail → the LB takes the
pod out, the pod stays alive and comes back as soon as the DB is back.

## Task 5 — Verifying horizontal scaling

In the course folder:

```bash
cd 7-benchmarking-and-scaling-scenarios/02-examples/docker_scale
docker compose up -d --build                      # 3 replicas (replicas: 3)
docker compose up -d --scale app=5 --no-recreate  # live to 5, Nginx keeps running
# wait 10 s
for i in {1..20}; do curl -s 127.0.0.1:5610/hello | jq -r .served_by; done | sort | uniq -c
docker compose down
```

Expected: 5 different hostnames, about 4 hits each.

**Extra question:** three lines in `nginx.conf` are responsible:
`resolver 127.0.0.11 valid=10s;` (ask Docker's DNS again every 10 s),
`zone api 64k;` (shared memory, so the upstream list can change at runtime) and
`server app:8000 resolve;` (every IP behind `app` becomes an upstream server).
Without them, Nginx resolves `app` only once at startup: the two new containers get
no traffic until someone runs `docker compose restart nginx`. If Nginx starts before
all replicas are in DNS, everything even lands on a single container.
