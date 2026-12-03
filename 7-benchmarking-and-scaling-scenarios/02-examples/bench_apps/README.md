# Bench apps — Flask vs. FastAPI twin

Identical endpoints in both frameworks, so you can benchmark fairly.

> All commands start in the course folder (`flask-fastapi-en-<version>/`) with the course venv active.
> No extra installation is needed.

## Starting

Two terminals, both in the course folder:

```bash
# Terminal 1: Flask on port 5601
cd 7-benchmarking-and-scaling-scenarios/02-examples/bench_apps/flask_app
gunicorn app:app --workers 4 --bind 127.0.0.1:5601

# Terminal 2: FastAPI on port 5602
cd 7-benchmarking-and-scaling-scenarios/02-examples/bench_apps/fastapi_app
uvicorn app:app --workers 4 --host 127.0.0.1 --port 5602
```

> **Windows:** gunicorn does not run on Windows. Start FastAPI as above with
> `uvicorn --workers`, which works everywhere. For the Flask app, either use WSL or
> fall back to `flask --app app run --port 5601` (dev server, a single process, so the
> numbers are not comparable with 4 gunicorn workers).

> **Gunicorn variant for FastAPI** (Linux/macOS):
> `gunicorn app:app -k uvicorn_worker.UvicornWorker --workers 4 --bind 127.0.0.1:5602`.
> The `uvicorn-worker` package is included in the course venv.
> The old class `uvicorn.workers.UvicornWorker` is **deprecated**.

Quick check:

```bash
curl -s http://127.0.0.1:5601/hello
curl -s http://127.0.0.1:5602/hello
```

## Endpoints

| Endpoint     | Load type | Expectation |
|--------------|-----------|-----------|
| `/hello`     | minimal   | FastAPI slightly ahead |
| `/slow-io`   | I/O-bound | FastAPI **clearly** ahead (async) |
| `/slow-cpu`  | CPU-bound | roughly equal (both limited by the GIL) |
| `/livez`     | Health    | both instant |

## Benchmark

```bash
ab -n 200 -c 20 -k http://127.0.0.1:5601/hello
ab -n 200 -c 20 -k http://127.0.0.1:5602/hello

# I/O-bound shows the difference
ab -n 40 -c 20 http://127.0.0.1:5601/slow-io
ab -n 40 -c 20 http://127.0.0.1:5602/slow-io
```

For `/slow-io` with 40 requests and 20 at a time: Flask (4 sync workers) manages 4 per
second, so it needs about 10 s. FastAPI (4 workers, one event loop each) waits for all 20
at once and is done after 2–3 s.

> **Why `127.0.0.1` instead of `localhost`?** On macOS, `ab` resolves `localhost` as
> IPv6 (`::1`), but the servers bind to IPv4, which gives
> `apr_socket_connect(): Invalid argument (22)`.

> **Note:** by default `/slow-io` waits 1 s locally (`asyncio.sleep(1)` or
> `time.sleep(1)`), so the demo works offline and no third-party service skews the
> numbers. For a real HTTP call, start the apps with
> `SLOW_IO_URL=https://httpbin.org/delay/1` in front of the start command.
