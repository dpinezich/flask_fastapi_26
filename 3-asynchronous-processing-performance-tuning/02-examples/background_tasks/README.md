# Background tasks demo

> Course venv active, all commands from the course folder.

Shows FastAPI's built-in `BackgroundTasks`: the response is returned immediately, the email is "sent" *afterwards*.

## Run

```bash
cd 3-asynchronous-processing-performance-tuning/02-examples/background_tasks
uvicorn app:app --port 5201
```

## Test

```bash
curl -s -w "  %{time_total} s\n" -X POST http://127.0.0.1:5201/orders \
  -H 'content-type: application/json' \
  -d '{"sku": "A1", "qty": 2, "email": "a@b.com"}'
# {"id":42,"sku":"A1","qty":2}  0.01 s
# the server log shows "[bg] Email to … sent" 2 s later
```

## Limitations

- No retries if the task crashes
- No persistence: server restart = task lost
- Not suitable for long-running or business-critical jobs → use a queue (Celery, RQ, arq)
