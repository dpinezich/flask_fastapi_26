# Sync vs. async demo

> Course venv active, all commands from the course folder.

Two endpoints with the **same** blocking code: three `GET /delay/1` calls one after another with the
sync client `httpx.Client`. The only difference is `def` versus `async def`.

- `/blocking`: `def` handler → runs in the thread pool → **~3 s**, the event loop stays free
- `/bad-async`: `async def` handler with a sync client → **~3 s** and blocks the event loop (the anti-pattern)

How to do it properly (`httpx.AsyncClient` + `asyncio.gather`) is what you find out yourself in the exercise.

## Run

Two terminals. First the delay server (artificial I/O, see `../delay_server/`):

```bash
cd 3-asynchronous-processing-performance-tuning/02-examples/delay_server
uvicorn app:app --port 5290
```

Then the demo:

```bash
cd 3-asynchronous-processing-performance-tuning/02-examples/sync_vs_async
uvicorn app:app --port 5200
```

## Measure

`-w "%{time_total}"` makes `curl` print the time **the client** waited:

```bash
curl -s -w "  %{time_total} s\n" http://127.0.0.1:5200/blocking
# {"elapsed_s":3.05,"mode":"blocking"}  3.06 s
curl -s -w "  %{time_total} s\n" http://127.0.0.1:5200/bad-async
# {"elapsed_s":3.02,"mode":"bad-async"}  3.02 s
```

Called one at a time, both look the same.

## Making the hidden blockage visible

Now send **two requests at the same time** each (the `&` sends the first one to the background):

```bash
curl -s -w "  %{time_total} s\n" http://127.0.0.1:5200/blocking & \
curl -s -w "  %{time_total} s\n" http://127.0.0.1:5200/blocking; wait
# both: elapsed_s ≈ 3.0, time_total ≈ 3.0 s

curl -s -w "  %{time_total} s\n" http://127.0.0.1:5200/bad-async & \
curl -s -w "  %{time_total} s\n" http://127.0.0.1:5200/bad-async; wait
# first:  elapsed_s ≈ 3.0, time_total ≈ 3.0 s
# second: elapsed_s ≈ 3.0, time_total ≈ 6 s
```

On Windows the line works exactly like this in **Git Bash**. PowerShell and cmd have no `&` for
background jobs; there (or if the output gets mixed up) use the script that starts two clients at once:

```bash
cd 3-asynchronous-processing-performance-tuning/02-examples/sync_vs_async
python two_clients.py bad-async
# Client 1: {"elapsed_s":3.04,"mode":"bad-async"}  3.10 s
# Client 2: {"elapsed_s":3.01,"mode":"bad-async"}  6.02 s
python two_clients.py blocking
```

With `/bad-async`, the timer inside the handler reports 3 s for both, but the second client waited
**twice as long**. Its request sat in the queue because the event loop was blocked by the first one, and a
timer inside the handler never sees that waiting time. So always measure from the outside (`curl -w`, a
load test), not only in the code.

`/blocking` does not have this problem: every request gets its own thread from the pool.
