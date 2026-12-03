# Exercise — Chapter 1: First endpoints and decision matrix

**Duration:** about 21 minutes, spread over three points in the chapter: task 1 after the live demo (6 min),
task 2 after the dependency injection block (8 min), task 3 as a group before the wrap-up (7 min).
**Goal:** Create your first endpoints in both frameworks and be able to justify a framework decision.

> Course venv active; every `cd` starts from the course folder `flask-fastapi-en-<version>/`.

---

## Starting point

You work in `03-exercises/starter/`. It contains copies of both demo apps; the demo in `02-examples/`
stays unchanged:

```
1-overview-and-comparison/03-exercises/starter/
├── hello_flask/app.py       # TODO tasks 1 and 2
├── hello_fastapi/app.py     # TODO tasks 1 and 2
└── test_endpoints.py        # self-check: green = done
```

The self-check runs without a server:

```bash
cd 1-overview-and-comparison/03-exercises/starter
pytest
```

At the start all 4 tests are red. That is intended.

---

## Task 1 — `/healthz` endpoint (6 min)

Extend **both** starter apps with an endpoint:

- Route: `GET /healthz`
- Response: `{"status": "ok"}`
- HTTP status code: `200`

A `/healthz` endpoint is **mandatory** in production. Load balancers and Kubernetes probes use it to decide whether traffic should be routed to your instance.

```bash
pytest -k healthz       # 2 tests green = task 1 done
```

> **Note:** For now a simple 200 OK is enough. The distinction between *liveness* and *readiness* and the details of health probes follow in **chapter 7**.

<details>
<summary>💡 Tip 1</summary>

Look at how `/hello` is built in each file. `/healthz` works exactly the same way, just with a
different path and different content.

</details>

<details>
<summary>💡 Tip 2</summary>

```python
# Flask
@app.route("/healthz")
def healthz():
    return jsonify(...)

# FastAPI
@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return ...
```

Status code 200 is the default in both frameworks; you don't need to set it.

</details>

If you also want to see the apps live (the ports differ from the demo, so both can run side by side):

```bash
# Terminal 1
cd 1-overview-and-comparison/03-exercises/starter/hello_flask
flask --app app run --port 5011

# Terminal 2
cd 1-overview-and-comparison/03-exercises/starter/hello_fastapi
uvicorn app:app --reload --port 5012

# Terminal 3
curl -s http://127.0.0.1:5011/healthz
curl -s http://127.0.0.1:5012/healthz
```

---

## Task 2 — `/version` endpoint (8 min)

Add another endpoint to both apps:

- Route: `GET /version`
- Response: `{"app": "hello-flask", "version": "0.1.0"}` or `{"app": "hello-fastapi", "version": "0.1.0"}`
- The values come from the constants `APP_NAME` and `APP_VERSION` at the top of the file, not as literal text in the response

```bash
pytest                  # all 4 tests green = done
```

<details>
<summary>💡 Tip 1</summary>

The constants belong at `# TODO task 2` at the top of the file, outside any function. The endpoint
then only reads them.

</details>

<details>
<summary>💡 Tip 2</summary>

```python
APP_NAME = "hello-flask"          # or "hello-fastapi"
APP_VERSION = "0.1.0"
```

The test checks that `{"app": APP_NAME, "version": APP_VERSION}` comes back.

</details>

<details>
<summary>💡 Tip 3</summary>

If you want to read the values from the environment (this comes back in chapter 8 as 12-factor config):

```python
APP_NAME = os.getenv("APP_NAME", "hello-flask")
APP_VERSION = os.getenv("APP_VERSION", "0.1.0")
```

`import os` is already in the starter.

</details>

---

## Task 3 — Decision matrix (7 min, together)

We fill in the matrix **together** for one project from the group (it can be a hypothetical one).
You can fill it in for your own team's project afterwards, as homework.

| Criterion | Weight (1–5) | Flask score (1–5) | FastAPI score (1–5) |
|-----------|:---:|:---:|:---:|
| New vs. existing | | | |
| Team experience | | | |
| Performance needs | | | |
| Importance of OpenAPI | | | |
| Templating/HTML needed | | | |
| Async I/O intensity | | | |

**Weighted score:** calculate `sum(weight × framework score)` for both frameworks.

**Question to reflect on:** Would you follow the matrix's recommendation? If not, which criterion is missing?

---

## Stretch goal — timing

If you finish tasks 1 and 2 early: start both apps (ports 5011 and 5012, see task 1) and measure the response time:

```bash
curl -s -w "\nTime: %{time_total}s\n" http://127.0.0.1:5011/healthz
curl -s -w "\nTime: %{time_total}s\n" http://127.0.0.1:5012/healthz
```

Run each command 10 times. What do you notice?

> **Careful:** On a single request the differences are minimal. You only see *real* performance differences under load, which is coming in chapter 7.

---

## Debrief

Nothing to hand in. At the end of the chapter we briefly show the sample solution in
`04-solutions/ch01_solution/` (the same tests are green there).
