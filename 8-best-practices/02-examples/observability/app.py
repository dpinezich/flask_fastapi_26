"""structlog + Prometheus + OpenTelemetry in one FastAPI app.

Tracing is optional and controlled by environment variables:
- OTEL_EXPORTER_OTLP_ENDPOINT set (e.g. http://127.0.0.1:4318) → spans via OTLP/HTTP
  to a collector/Jaeger
- OTEL_CONSOLE=1 → spans on the console (to look at them without a collector)
- otherwise: no tracing, no overhead
"""
import logging
import os
import time
from uuid import uuid4

import structlog
from fastapi import FastAPI, Request, Response
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    ConsoleSpanExporter,
    SimpleSpanProcessor,
)
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ],
    # Without wrapper_class, structlog does not filter by level —
    # logging.basicConfig alone would have no effect here.
    wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
)
log = structlog.get_logger()

REQUESTS = Counter(
    "http_requests_total", "Total HTTP requests", ["method", "path", "status"]
)
DURATION = Histogram(
    "http_request_duration_seconds", "Request duration", ["path"]
)


def setup_tracing(app: FastAPI) -> None:
    """Set up the TracerProvider + exporter, then instrument FastAPI.

    Order matters: without a TracerProvider of your own, OTel only creates
    no-op spans, and an exporter would have nothing to export.
    """
    use_otlp = bool(os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"))
    if not use_otlp and os.getenv("OTEL_CONSOLE") != "1":
        return
    provider = TracerProvider(
        resource=Resource.create({SERVICE_NAME: "observability-demo"})
    )
    if use_otlp:
        # reads OTEL_EXPORTER_OTLP_ENDPOINT itself and appends /v1/traces
        provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    else:
        provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
    trace.set_tracer_provider(provider)
    FastAPIInstrumentor.instrument_app(app)


def create_app() -> FastAPI:
    app = FastAPI(title="Observable API")

    @app.middleware("http")
    async def add_request_id(request: Request, call_next):
        rid = request.headers.get("X-Request-ID") or str(uuid4())
        structlog.contextvars.bind_contextvars(request_id=rid, path=request.url.path)
        start = time.perf_counter()
        response = None
        try:
            response = await call_next(request)
            return response
        finally:
            elapsed = time.perf_counter() - start
            status_code = response.status_code if response is not None else 500
            # Route template instead of the raw path as label: /notes/{id} instead
            # of /notes/1, /notes/2, … — raw paths (IDs, bot scans) make the
            # label cardinality grow without bound.
            route = request.scope.get("route")
            path_label = route.path_format if route else "unmatched"
            DURATION.labels(path_label).observe(elapsed)
            REQUESTS.labels(request.method, path_label, status_code).inc()
            log.info(
                "request_done",
                method=request.method,
                status=status_code,
                duration_ms=round(elapsed * 1000, 2),
            )
            if response is not None:
                response.headers["X-Request-ID"] = rid
            structlog.contextvars.clear_contextvars()

    @app.get("/hello")
    async def hello():
        log.info("hello_called")
        return {"msg": "hi"}

    @app.get("/livez")
    async def livez():
        return {"ok": True}

    # A route, not app.mount("/metrics", make_asgi_app()): a mount answers
    # /metrics with 307 → /metrics/, so curl without -L sees nothing.
    @app.get("/metrics", include_in_schema=False)
    def metrics() -> Response:
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    setup_tracing(app)
    return app


app = create_app()
