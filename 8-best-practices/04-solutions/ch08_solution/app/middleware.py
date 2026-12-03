"""Request ID + metrics + structured log entry per request."""
import time
from uuid import uuid4

import structlog
from fastapi import Request

from .metrics import DURATION, REQUESTS

log = structlog.get_logger()


async def request_id_middleware(request: Request, call_next):
    rid = request.headers.get("X-Request-ID") or str(uuid4())
    structlog.contextvars.bind_contextvars(
        request_id=rid, path=request.url.path, method=request.method
    )
    start = time.perf_counter()
    response = None
    try:
        response = await call_next(request)
        return response
    finally:
        elapsed = time.perf_counter() - start
        status_code = response.status_code if response is not None else 500
        # Route template instead of the raw path as label: /v2/notes/{note_id}
        # instead of /v2/notes/1, /v2/notes/2, … — raw paths (IDs, bot scans)
        # make the label cardinality grow without bound.
        route = request.scope.get("route")
        path_label = route.path_format if route else "unmatched"
        DURATION.labels(path_label).observe(elapsed)
        REQUESTS.labels(request.method, path_label, status_code).inc()
        log.info("request_done", status=status_code, duration_ms=round(elapsed * 1000, 2))
        if response is not None:
            response.headers["X-Request-ID"] = rid
        structlog.contextvars.clear_contextvars()
