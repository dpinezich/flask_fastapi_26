# Chapter 3 — Sample solution

> Course venv active, all commands from the course folder.

## Run

The delay server in its own terminal (see `02-examples/delay_server/`), then the sample solution:

```bash
cd 3-asynchronous-processing-performance-tuning/02-examples/delay_server
uvicorn app:app --port 5290
```

```bash
cd 3-asynchronous-processing-performance-tuning/04-solutions/ch03_solution
uvicorn app:app --port 5210
```

## Expected numbers

Three calls with a 1 s delay each. Measured with the local delay server; with httpbin.org each call takes
more like 1.3–1.5 s, the ratios stay the same.

| Endpoint | Time (`time_total`) | Ratio |
|----------|------|------|
| `/sync-serial` | ~3.0 s | ≈ 3× |
| `/async-serial` | ~3.0 s | ≈ 3× |
| `/async-parallel` | ~1.0 s | ≈ 1× |
| `/blocking-evil` | ~3.0 s, **blocks** all other requests | |

## Answers

**1. Which variant is the fastest?**
`/async-parallel`. The three calls run almost simultaneously, because the event loop sends out further calls while it waits.

**2. Which variant is surprisingly slow?**
`/async-serial`: async on its own makes **nothing** faster. You need *parallel* execution (`asyncio.gather` / `asyncio.create_task`).

**3. `httpx.Client` in `async def`?**
The sync call blocks the event loop for the entire duration (~3 s). Other requests on the same worker instance wait. **Don't.**

## Observing `/blocking-evil`

```bash
curl -s -w "  %{time_total} s\n" http://127.0.0.1:5210/blocking-evil & \
sleep 0.5; curl -s -w "  %{time_total} s\n" http://127.0.0.1:5210/async-parallel; wait
# {"elapsed_s":3.01,"mode":"blocking-evil"}  3.01 s
# {"elapsed_s":1.01,"mode":"async-parallel"}  3.5 s
```

`/async-parallel` reports 1 s inside the handler, but the client waited about 3.5 s: the request arrived after 0.5 s,
while `time.sleep(3)` was blocking the event loop, and was only accepted afterwards. The timer inside the handler
only starts once the handler runs, so it never sees this waiting time. The whole worker process was blocked
for 3 s; only a measurement from the outside (`curl -w`, a load test) shows it.

Without `sleep 0.5` the result depends on which handler starts first: if `/async-parallel` starts first,
its handler timer also reports ~4 s, because the loop was blocked in the middle of its `gather`.
