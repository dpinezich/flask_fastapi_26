"""Prometheus metric definitions."""
from prometheus_client import Counter, Histogram

REQUESTS = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "path", "status"],
)

DURATION = Histogram(
    "http_request_duration_seconds",
    "Request duration in seconds",
    ["path"],
)
