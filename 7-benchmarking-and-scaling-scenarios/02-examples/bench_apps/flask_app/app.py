"""Flask twin — identical endpoints to fastapi_app, for fair benchmarks."""
import hashlib
import os
import time

import requests
from flask import Flask, jsonify

app = Flask(__name__)

# Default: /slow-io waits 1 s locally (works offline, no third-party load in the benchmark).
# For a real HTTP call: set SLOW_IO_URL=https://httpbin.org/delay/1.
SLOW_IO_URL = os.environ.get("SLOW_IO_URL")


@app.get("/hello")
def hello():
    return jsonify(msg="hi")


@app.get("/slow-io")
def slow_io():
    if SLOW_IO_URL:
        r = requests.get(SLOW_IO_URL, timeout=5)
        return jsonify(waited="http", length=len(r.text))
    # Blocking wait: the worker (or thread) is busy for the whole second.
    time.sleep(1)
    return jsonify(waited="sleep", seconds=1)


@app.get("/slow-cpu")
def slow_cpu():
    # CPU-bound: 300k iterations ≈ clearly measurable milliseconds,
    # identical to the FastAPI twin; both are GIL-bound here.
    h = hashlib.sha256()
    for i in range(300_000):
        h.update(str(i).encode())
    return jsonify(digest=h.hexdigest()[:16])


@app.get("/livez")
def livez():
    return jsonify(ok=True)


if __name__ == "__main__":
    app.run(port=5601)
