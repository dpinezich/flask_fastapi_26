"""Streaming and SSE with Flask: generators instead of async.

Run (from the course folder):
    cd 3-asynchronous-processing-performance-tuning/02-examples/live_connections
    flask --app flask_app run --port 5203
Try it out:
    curl -N http://127.0.0.1:5203/events                       → SSE stream
    curl -s http://127.0.0.1:5203/export.csv | wc -l           → streamed CSV download (default 100,000 rows)

Works, but at a price: every open stream occupies a thread or worker
for its entire duration. 100 viewers on the SSE ticker = 100 threads.
Flask can only do WebSockets with extra packages (e.g. flask-sock), with the same problem.
"""
import json
import time
from datetime import datetime, timezone

from flask import Flask, Response, request, stream_with_context

app = Flask(__name__)


@app.get("/events")
def events():
    count = min(request.args.get("count", 10, type=int), 1000)
    interval = min(request.args.get("interval", 1.0, type=float), 10)

    def generate():
        for n in range(1, count + 1):
            tick = {"n": n, "time": datetime.now(timezone.utc).strftime("%H:%M:%S")}
            yield f"data: {json.dumps(tick)}\n\n"  # SSE format by hand
            time.sleep(interval)  # blocks this thread

    return Response(generate(), mimetype="text/event-stream")


@app.get("/export.csv")
def export_csv():
    rows = min(request.args.get("rows", 100_000, type=int), 1_000_000)

    @stream_with_context  # request stays available inside the generator
    def generate():
        yield "id,value\n"
        for i in range(rows):
            yield f"{i},{i * i}\n"

    return Response(
        generate(),
        mimetype="text/csv",
        headers={"Content-Disposition": 'attachment; filename="export.csv"'},
    )
