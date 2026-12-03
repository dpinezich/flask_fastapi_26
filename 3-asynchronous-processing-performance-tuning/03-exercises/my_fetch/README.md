# Starter — exercise for chapter 3: sync vs. async

> Course venv active, all commands from the course folder.

Starter for the exercise (see `../ch03_exercise.md`).

`GET /sync-serial` is already fully implemented. You add `GET /async-serial` and `GET /async-parallel`; the TODOs in `app.py` guide you.

## Run

First, in its own terminal, the delay server (artificial I/O, responds after 1 s):

```bash
cd 3-asynchronous-processing-performance-tuning/02-examples/delay_server
uvicorn app:app --port 5290
```

Then the starter:

```bash
cd 3-asynchronous-processing-performance-tuning/03-exercises/my_fetch
uvicorn app:app --reload --port 5210
```

## Measure

```bash
curl -s -w "  %{time_total} s\n" http://127.0.0.1:5210/sync-serial
curl -s -w "  %{time_total} s\n" http://127.0.0.1:5210/async-serial
curl -s -w "  %{time_total} s\n" http://127.0.0.1:5210/async-parallel
```

## Tip

With internet access, httpbin.org also works instead of the delay server:
`DELAY_URL=https://httpbin.org/delay/1 uvicorn app:app --reload --port 5210`.
