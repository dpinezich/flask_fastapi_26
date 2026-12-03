# Exercise — Chapter 3: Measuring sync vs. async

**Duration:** about 18 minutes
**Goal:** See in your own code how parallel async I/O calls reduce latency.

> Course venv active, all commands from the course folder.

---

## Setup

In the `my_fetch/` folder you'll find a starter: `app.py` with the finished endpoint `GET /sync-serial` (sync handler, **httpx.Client**, 3 calls in series).

Add the two missing endpoints (TODOs in the starter):

- `GET /async-serial`: async handler, **httpx.AsyncClient**, 3 calls in series
- `GET /async-parallel`: async handler, `asyncio.gather(...)` over 3 calls

All three endpoints call `http://127.0.0.1:5290/delay/1` three times (local delay server, responds after 1 s)
and return the time measured inside the handler.

<details>
<summary>💡 Tip 1</summary>

For `/async-serial`, copy `sync_serial` and change three things: `def` → `async def`,
`with httpx.Client(...)` → `async with httpx.AsyncClient(...)` and `await` in front of `client.get(URL)`.

</details>

<details>
<summary>💡 Tip 2</summary>

`asyncio.gather` takes the coroutines as separate arguments: `await asyncio.gather(a, b, c)`.
You unpack a list of coroutines with `*`. Important: `client.get(URL)` **without** `await` returns
a coroutine that is not running yet. Only `gather` starts all three.

</details>

<details>
<summary>💡 Tip 3</summary>

```python
@app.get("/async-parallel")
async def async_parallel():
    t0 = time.perf_counter()
    async with httpx.AsyncClient(timeout=10) as client:
        await asyncio.gather(*[client.get(URL) for _ in range(N)])
    return {"elapsed_s": round(time.perf_counter() - t0, 2), "mode": "async-parallel"}
```

</details>

**Terminal 1**: the delay server (keep it running for the whole exercise, no internet needed):

```bash
cd 3-asynchronous-processing-performance-tuning/02-examples/delay_server
uvicorn app:app --port 5290
```

**Terminal 2**: your app:

```bash
cd 3-asynchronous-processing-performance-tuning/03-exercises/my_fetch
uvicorn app:app --reload --port 5210
```

---

## Measurements

**Terminal 3.** `-w "%{time_total}"` makes `curl` print how long the client waited:

```bash
curl -s -w "  %{time_total} s\n" http://127.0.0.1:5210/sync-serial
curl -s -w "  %{time_total} s\n" http://127.0.0.1:5210/async-serial
curl -s -w "  %{time_total} s\n" http://127.0.0.1:5210/async-parallel
```

Run each three times; take the median. Compare `elapsed_s` (timer inside the handler) with `time_total` (client).

---

## Evaluation questions

1. **Which variant is the fastest?** Why?
2. **Which variant is surprisingly slow?** Why?
3. What would happen if you used `httpx.Client()` (sync) instead of `httpx.AsyncClient()` in `async-serial`?

---

## Stretch goals

- Start **ten** clients in parallel against `/async-parallel` and check whether the latency stays stable:
  ```bash
  for i in $(seq 10); do curl -s -o /dev/null -w "%{time_total}\n" http://127.0.0.1:5210/async-parallel & done; wait
  ```
- Build an endpoint `/blocking-evil` that does `time.sleep(3)` in an `async def`. Send it, and half a second
  later `/async-parallel`:
  ```bash
  curl -s -w "  %{time_total} s\n" http://127.0.0.1:5210/blocking-evil & \
  sleep 0.5; curl -s -w "  %{time_total} s\n" http://127.0.0.1:5210/async-parallel; wait
  ```
  What does `/async-parallel` report as `elapsed_s`, and what as `time_total`? Where does the difference come from?

---

## Tips

- `time.perf_counter()` is suitable for measuring time in the handler, but it only sees the time **inside** the handler
- The median smooths out fluctuations
- With internet access, httpbin.org also works: `DELAY_URL=https://httpbin.org/delay/1 uvicorn app:app --reload --port 5210`
  (each call then takes more like 1.3–1.5 s, the ratios stay the same)
