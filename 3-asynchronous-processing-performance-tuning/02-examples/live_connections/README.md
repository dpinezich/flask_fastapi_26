# Long-lived connections — WebSocket, SSE, streaming

> Course venv active, all commands from the course folder.

Three ways to keep a connection open for longer than one request/response cycle.

| Endpoint | Technique | Direction | FastAPI | Flask |
|---|---|---|---|---|
| `/ws/chat` | WebSocket | both | `@app.websocket` | only with flask-sock |
| `/events` | Server-sent events | server → client | `response_class=EventSourceResponse` + `yield` | generator, SSE format by hand |
| `/export.csv` | Streaming | server → client | `StreamingResponse` | `Response(generator)` |

```bash
cd 3-asynchronous-processing-performance-tuning/02-examples/live_connections
uvicorn fastapi_app:app --reload --port 5202
flask --app flask_app run --port 5203      # second terminal, same folder
python -m pytest -q                        # tests, same folder
```

## Try it out

- Open `http://127.0.0.1:5202/` in **two** browser tabs: messages appear in both (broadcast),
  and the SSE ticker runs underneath.
- `curl -N http://127.0.0.1:5202/events` shows the raw SSE format (`data: {...}` + blank line).
- `curl -s "http://127.0.0.1:5202/export.csv?rows=1000000" | wc -l`: a million rows (plus the header line),
  without the app holding them in memory. Without `?rows=` the endpoint returns 100,000 rows.

## Food for thought

- The chat room lives in the process. With `--workers 4`, clients in different workers don't see each other.
  Solution: a shared channel (Redis Pub/Sub, NATS …).
- In Flask, every open SSE stream occupies a thread. Ten tabs with the ticker = ten blocked threads.
  In FastAPI, it's ten waiting coroutines in one worker.
