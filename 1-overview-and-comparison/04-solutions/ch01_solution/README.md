# Chapter 1 — Sample solution

> Course venv active; every `cd` starts from the course folder `flask-fastapi-en-<version>/`.

## Tasks 1 & 2 — `/healthz` and `/version`

See `hello_flask/app.py` and `hello_fastapi/app.py`: the starter from `03-exercises/starter/` with the
TODOs filled in, same names.

**Self-check** (the same tests as in the starter, all green here):

```bash
cd 1-overview-and-comparison/04-solutions/ch01_solution
pytest
```

**Run:**

```bash
# Terminal 1
cd 1-overview-and-comparison/04-solutions/ch01_solution/hello_flask
flask --app app run --port 5011

# Terminal 2
cd 1-overview-and-comparison/04-solutions/ch01_solution/hello_fastapi
uvicorn app:app --reload --port 5012
```

**Test:**

```bash
curl http://127.0.0.1:5011/healthz   # {"status":"ok"}
curl http://127.0.0.1:5011/version   # {"app":"hello-flask","version":"0.1.0"}

curl http://127.0.0.1:5012/healthz   # {"status":"ok"}
curl http://127.0.0.1:5012/version   # {"app":"hello-fastapi","version":"0.1.0"}
```

**Differences in the code:**

- Flask: `jsonify(...)` + a `(body, status)` tuple for non-200 codes
- FastAPI: return a Python dict, status code via `status_code=` or a `Response` object
- FastAPI: the type annotation `-> dict[str, str]` is optional but best practice; Pydantic then takes care of serialisation and the OpenAPI schema

## Task 3 — Matrix

Example result for a fictional team (a legacy Flask team building a new internal admin API):

| Criterion | Weight | Flask | FastAPI | F×W | FA×W |
|-----------|:---:|:---:|:---:|:---:|:---:|
| New vs. existing | 3 | 2 | 5 | 6 | 15 |
| Team experience | 5 | 5 | 2 | 25 | 10 |
| Performance needs | 2 | 3 | 5 | 6 | 10 |
| Importance of OpenAPI | 4 | 2 | 5 | 8 | 20 |
| Templating/HTML | 2 | 5 | 3 | 10 | 6 |
| Async I/O | 1 | 2 | 5 | 2 | 5 |
| **Total** | | | | **57** | **66** |

→ The matrix recommends FastAPI, but **team experience** (weight 5!) can tip the decision. In cases like this, start with a **pilot project**.

## Stretch goal — timing

Typical local values (dev machine, idle, 10 requests):

| Framework | Median response time |
|-----------|----------------------|
| Flask | ~2–4 ms |
| FastAPI (uvicorn) | ~2–4 ms |

For a single request the overhead of both frameworks is negligible. The difference only becomes visible under load, see chapter 7.
