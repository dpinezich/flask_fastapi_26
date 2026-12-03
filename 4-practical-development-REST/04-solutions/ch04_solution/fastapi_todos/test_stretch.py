"""Stretch goal keyset pagination: only in the sample solution.

    python -m pytest test_stretch.py
"""
import os
import tempfile

os.environ.setdefault("TODOS_DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/test_todos.db")

import pytest  # noqa: E402
from app.db import Base, engine  # noqa: E402
from app.main import app  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with TestClient(app) as c:
        yield c


def test_keyset_walks_all_rows_once_and_keeps_q(client):
    for i in range(1, 8):
        client.post("/todos", json={"title": f"Milk {i}"})
        client.post("/todos", json={"title": f"Bread {i}"})
    seen, after_id = [], 0
    while True:
        page = client.get("/todos", params={"q": "milk", "after_id": after_id, "limit": 3}).json()
        if not page:
            break
        seen += [t["title"] for t in page]
        after_id = page[-1]["id"]
    assert seen == [f"Milk {i}" for i in range(1, 8)]


def test_limit_is_bounded(client):
    assert client.get("/todos", params={"limit": 0}).status_code == 422
    assert client.get("/todos", params={"limit": 101}).status_code == 422
