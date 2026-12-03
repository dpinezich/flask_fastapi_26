"""Tests for WebSocket, SSE and streaming.

Run:
    pytest -q
"""
import json

import fastapi_app
import flask_app
from fastapi.testclient import TestClient

client = TestClient(fastapi_app.app)


def test_chat_broadcast_reaches_all_clients():
    # 'with TestClient(...)': both connections share one event loop, as under uvicorn.
    # Without it each connection gets its own loop, and broadcasting across loops
    # occasionally loses a message (the test hung on Python 3.11).
    with TestClient(fastapi_app.app) as c, c.websocket_connect("/ws/chat?name=ada") as ada:
        assert "ada is here" in ada.receive_text()
        with c.websocket_connect("/ws/chat?name=bob") as bob:
            assert "bob is here" in ada.receive_text()
            assert "bob is here" in bob.receive_text()
            bob.send_text("hello")
            assert ada.receive_text() == "bob: hello"
            assert bob.receive_text() == "bob: hello"
        assert "bob has left" in ada.receive_text()


def parse_sse(text: str) -> list[dict]:
    return [json.loads(line[6:]) for line in text.splitlines() if line.startswith("data: ")]


def test_fastapi_sse():
    r = client.get("/events?count=3&interval=0")
    assert r.headers["content-type"].startswith("text/event-stream")
    assert [e["n"] for e in parse_sse(r.text)] == [1, 2, 3]


def test_flask_sse():
    r = flask_app.app.test_client().get("/events?count=3&interval=0")
    assert r.mimetype == "text/event-stream"
    assert [e["n"] for e in parse_sse(r.get_data(as_text=True))] == [1, 2, 3]


def test_fastapi_csv_stream():
    with client.stream("GET", "/export.csv?rows=1000") as r:
        lines = list(r.iter_lines())
    assert lines[0] == "id,value"
    assert lines[-1] == "999,998001"
    assert len(lines) == 1001


def test_flask_csv_stream():
    r = flask_app.app.test_client().get("/export.csv?rows=1000")
    lines = r.get_data(as_text=True).splitlines()
    assert lines[0] == "id,value" and len(lines) == 1001


def test_browser_page():
    assert "new WebSocket" in client.get("/").text
