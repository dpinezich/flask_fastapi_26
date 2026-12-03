# Observability — structlog + Prometheus + OTel

Run every command in the course folder `flask-fastapi-en-<version>/` with the course venv
active (the packages, OpenTelemetry included, are already installed):

```bash
cd 8-best-practices/02-examples/observability
```

## Running it

```bash
uvicorn app:app --port 5710
```

## Testing

In a second terminal:

```bash
curl -H "X-Request-ID: demo-123" 127.0.0.1:5710/hello
```

The log lines in the first terminal contain the request ID and the path:

```json
{"event":"hello_called","request_id":"demo-123","path":"/hello","level":"info",...}
{"event":"request_done","method":"GET","status":200,"duration_ms":1.42,...}
```

Fetching the metrics:

```bash
curl -s 127.0.0.1:5710/metrics | grep http_request
```

`/metrics` is a normal route. With `app.mount("/metrics", make_asgi_app())` you
would get a 307 to `/metrics/`, and `curl` without `-L` then shows nothing.

## OpenTelemetry

`app.py` sets up tracing in `setup_tracing()`, but only when an environment
variable asks for it. The order inside is the usual one:

```python
provider = TracerProvider(resource=Resource.create({SERVICE_NAME: "observability-demo"}))
provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))  # target: OTLP/HTTP
trace.set_tracer_provider(provider)          # set the provider first …
FastAPIInstrumentor.instrument_app(app)      # … then instrument
```

Without a `TracerProvider` of your own, OTel only creates no-op spans, so there is nothing to export.

**Spans on the console** (no extra infrastructure):

```bash
OTEL_CONSOLE=1 uvicorn app:app --port 5710
```

**Spans to Jaeger** (needs Docker; the Jaeger UI on its standard port 16686,
OTLP/HTTP on 4318):

```bash
docker run --rm -p 16686:16686 -p 4318:4318 jaegertracing/jaeger:latest
OTEL_EXPORTER_OTLP_ENDPOINT=http://127.0.0.1:4318 uvicorn app:app --port 5710
```

Send a few requests to `/hello`, then open http://127.0.0.1:16686 and pick the
service `observability-demo`.

The exporter in the course venv speaks OTLP over **HTTP** (port 4318). Port 4317 is
the gRPC variant, which needs the package `opentelemetry-exporter-otlp-proto-grpc`.
