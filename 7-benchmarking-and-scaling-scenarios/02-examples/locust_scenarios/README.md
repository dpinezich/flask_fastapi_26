# Locust scenarios

Two scenarios (switch with `-f`):

- `locustfile.py`: realistic user, 5× list, 3× get, 1× create,
  think time via `wait_time`
- `locustfile_spike.py`: load spike, many users without think time, short run

The target is the Notes API from chapter 6 (sample solution) on port 5600.

> All commands start in the course folder (`flask-fastapi-en-<version>/`) with the course venv
> active (Locust is included).

## Starting

Notes API (terminal 1):

```bash
cd 6-focus-on-testability-and-extensibility/04-solutions/ch06_solution
uvicorn app.main:app --port 5600
```

Locust with the web UI (terminal 2):

```bash
cd 7-benchmarking-and-scaling-scenarios/02-examples/locust_scenarios
locust -f locustfile.py --host=http://127.0.0.1:5600
# then open http://localhost:8089 (Locust's own web UI, default port)
```

Headless mode for CI:

```bash
locust -f locustfile.py --host=http://127.0.0.1:5600 \
  --users 50 --spawn-rate 10 --run-time 1m --headless \
  --csv=results
```

Spike profile (30 s, 200 users, no think time):

```bash
locust -f locustfile_spike.py --host=http://127.0.0.1:5600 \
  --users 200 --spawn-rate 200 --run-time 30s --headless --csv=spike
```

Results:

- `results_stats.csv`: rps, p95, p99 per endpoint
- `results_failures.csv`: failures per endpoint

> **State per worker:** the Notes API stores data in memory. If you start it with
> `--workers 4`, every worker has its own list: `GET /notes/{id}` then often reaches a
> worker that has never seen the note and answers `404`. That is why `locustfile.py`
> deliberately does not count this `404` as a failure. In real systems the state lives
> in a DB, so this does not happen.
