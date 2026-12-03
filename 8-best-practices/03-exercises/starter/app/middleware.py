"""Task 1 (request ID) + task 2 (metrics per request).

TODO:
- request_id_middleware(request, call_next):
  - read the X-Request-ID header or generate uuid4()
  - structlog.contextvars.bind_contextvars(request_id=..., path=..., method=...)
  - measure the duration, fill Counter/Histogram
    (label: route template `request.scope.get("route").path_format`, fallback
    "unmatched" — NOT request.url.path, otherwise the label cardinality explodes)
  - log.info('request_done', status=..., duration_ms=...)
  - return X-Request-ID in the response header
  - structlog.contextvars.clear_contextvars() in the finally

Scaffold (as on the "Request ID" slide):

    response = None
    try:
        response = await call_next(request)
        return response
    finally:
        ...  # duration, metrics, log line, header, clear_contextvars()
"""
import time  # noqa: F401
from uuid import uuid4  # noqa: F401

import structlog  # noqa: F401
from fastapi import Request  # noqa: F401

# from .metrics import DURATION, REQUESTS  # enable after task 2

log = structlog.get_logger()


async def request_id_middleware(request, call_next):
    # TODO: implement
    return await call_next(request)
