# k6 — load testing in the pipeline

The target is the Notes API from chapter 6 (sample solution), started on port 5600 as in
the exercise (`03-exercises/ch07_exercise.md`, task 1).

> All commands start in the course folder (`flask-fastapi-en-<version>/`). k6 is a separate
> program (Go), not part of the course venv.

Installation:

```bash
brew install k6          # macOS
# Linux/Windows: see https://grafana.com/docs/k6/latest/set-up/install-k6/
```

Start the Notes API (terminal 1):

```bash
cd 6-focus-on-testability-and-extensibility/04-solutions/ch06_solution
uvicorn app.main:app --port 5600
```

Run it locally (terminal 2):

```bash
cd 7-benchmarking-and-scaling-scenarios/02-examples/k6
k6 run script.js
# or with your own host URL:
BASE=http://127.0.0.1:5600 k6 run script.js
```

The `thresholds` in `options` make the run **fail with exit code 99**
if p95 > 300 ms or the error rate > 1%. Perfect for CI:

```yaml
# .github/workflows/loadtest.yml (excerpt)
- uses: grafana/setup-k6-action@v1
- run: k6 run 7-benchmarking-and-scaling-scenarios/02-examples/k6/script.js
```

> **Note on tail latency:** the `stages` here are a **closed-loop** model
> (each VU waits for the response), which underestimates tail latency
> (coordinated omission). For more realistic p99 values, use the
> `constant-arrival-rate` executor (open model).
