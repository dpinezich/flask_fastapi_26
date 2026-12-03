"""Minimal FastAPI app with the hostname in the response: shows that the LB distributes requests."""
import socket
from itertools import count

from fastapi import FastAPI, HTTPException

app = FastAPI()
HOST = socket.gethostname()

# Demo counter: simulates a downstream dependency that fails once every
# 10 requests (curl /readyz in a loop shows the pattern). The counter lives
# per worker process: with --workers 2 and 3 replicas, six counters count on
# their own. Note: OSS Nginx does NOT do active health checks; the 503 is
# passed straight through to the client. Only an orchestrator takes the container out of rotation
# (Kubernetes readiness probe or the Compose healthcheck).
_readyz_counter = count(1)


@app.get("/hello")
async def hello():
    return {"msg": "hi", "served_by": HOST}


@app.get("/livez")
async def livez():
    # Liveness: only "is the process running?". NEVER check downstreams,
    # otherwise Kubernetes kills the pod even though the DB is to blame.
    return {"ok": True}


@app.get("/readyz")
async def readyz():
    # Readiness: "can I serve traffic right now?". In production, a real
    # check goes here, e.g. `await db.execute(text("SELECT 1"))`. We simulate
    # a flaky dependency so you can see the 503 behaviour in the demo.
    if next(_readyz_counter) % 10 == 0:
        raise HTTPException(status_code=503, detail="downstream not ready")
    return {"ok": True, "served_by": HOST}
