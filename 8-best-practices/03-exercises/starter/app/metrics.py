"""Task 2 — Prometheus metrics.

TODO:
- Counter REQUESTS: name 'http_requests_total', labels [method, path, status].
- Histogram DURATION: name 'http_request_duration_seconds', label [path].
- Expose them in main.py as a route @app.get('/metrics') (see the TODO there),
  not as a mount: that answers with 307 → /metrics/.
"""
from prometheus_client import Counter, Histogram  # noqa: F401

# TODO: REQUESTS = Counter(...)
# TODO: DURATION = Histogram(...)
