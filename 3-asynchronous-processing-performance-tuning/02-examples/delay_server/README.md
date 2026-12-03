# Delay server — artificial I/O

> Course venv active, all commands from the course folder.

A tiny server with a single endpoint: `GET /delay/{seconds}` responds after exactly that many seconds
(like `httpbin.org/delay/{n}`, but local, without internet or Docker). It waits with `asyncio.sleep`
and serves any number of requests at the same time.

Used by the `sync_vs_async` demo and by the `my_fetch` exercise (and its sample solution). Keep it running
in **its own terminal** throughout the demo and the exercise.

## Run

```bash
cd 3-asynchronous-processing-performance-tuning/02-examples/delay_server
uvicorn app:app --port 5290
```

## Test

```bash
curl -s -w "  %{time_total} s\n" http://127.0.0.1:5290/delay/1
# {"delay":1.0}  1.006 s
```

## Prefer httpbin.org?

The demo and the exercise read the target URL from the `DELAY_URL` environment variable:

```bash
DELAY_URL=https://httpbin.org/delay/1 uvicorn app:app --port 5200
```

Over the internet each call takes more like 1.3–1.5 s instead of 1 s; the ratios stay the same.
