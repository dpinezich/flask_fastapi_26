"""Stretch goal keyset pagination: only in the sample solution.

    python -m pytest test_stretch.py
"""
import pytest
from app import create_app


@pytest.fixture
def client():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    with app.test_client() as c:
        yield c


def test_keyset_walks_all_rows_once_and_keeps_q(client):
    for i in range(1, 8):
        client.post("/todos", json={"title": f"Milk {i}"})
        client.post("/todos", json={"title": f"Bread {i}"})
    seen, after_id = [], 0
    while True:
        params = {"q": "milk", "after_id": after_id, "limit": 3}
        page = client.get("/todos", query_string=params).get_json()
        if not page:
            break
        seen += [t["title"] for t in page]
        after_id = page[-1]["id"]
    assert seen == [f"Milk {i}" for i in range(1, 8)]


def test_limit_is_bounded(client):
    assert client.get("/todos", query_string={"limit": 0}).status_code == 422
    assert client.get("/todos", query_string={"limit": 101}).status_code == 422
