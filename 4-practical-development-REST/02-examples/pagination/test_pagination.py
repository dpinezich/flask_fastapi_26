"""Both approaches return the same data, keyset stays stable on inserts.

Run (in the pagination/ folder):
    python -m pytest
"""
import app as demo
import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    with TestClient(demo.app) as c:  # "with" starts the lifespan → seed()
        yield c


def walk_cursor(client, limit):
    ids, cursor = [], None
    while True:
        params = {"limit": limit} | ({"cursor": cursor} if cursor else {})
        body = client.get("/cursor/todos", params=params).json()
        ids += [t["id"] for t in body["data"]]
        cursor = body["meta"]["next_cursor"]
        if cursor is None:
            return ids


def test_offset_first_page(client):
    body = client.get("/offset/todos", params={"limit": 5, "offset": 10}).json()
    assert [t["id"] for t in body["data"]] == [11, 12, 13, 14, 15]
    assert body["meta"]["total"] == demo.SEED_ROWS


def test_cursor_walks_all_rows_exactly_once(client):
    # 7 doesn't divide 200 evenly and cuts through groups with the same created_at
    assert walk_cursor(client, limit=7) == list(range(1, demo.SEED_ROWS + 1))


def test_link_header_points_to_next_page(client):
    r = client.get("/cursor/todos", params={"limit": 3})
    assert r.headers["link"].endswith('rel="next"')
    assert r.json()["meta"]["next_cursor"] in r.headers["link"]


def test_last_page_has_no_cursor(client):
    r = client.get("/cursor/todos", params={"limit": 100})
    cursor = r.json()["meta"]["next_cursor"]
    last = client.get("/cursor/todos", params={"limit": 100, "cursor": cursor})
    assert last.json()["meta"]["next_cursor"] is None
    assert "link" not in last.headers


def test_broken_cursor_is_400(client):
    assert client.get("/cursor/todos", params={"cursor": "broken"}).status_code == 400


def test_insert_shifts_offset_but_not_cursor(client):
    """Insert a new row at the front while someone is paging."""
    page1_offset = client.get("/offset/todos", params={"limit": 10}).json()["data"]
    page1_cursor = client.get("/cursor/todos", params={"limit": 10}).json()

    with demo.SessionLocal() as db:
        early = demo.datetime(2025, 12, 31, tzinfo=demo.timezone.utc)
        db.add(demo.Todo(id=10_000, title="New at the very front", created_at=early))
        db.commit()

    page2_offset = client.get("/offset/todos", params={"limit": 10, "offset": 10}).json()["data"]
    page2_cursor = client.get(
        "/cursor/todos", params={"limit": 10, "cursor": page1_cursor["meta"]["next_cursor"]}
    ).json()["data"]

    # Offset: todo 10 slides onto page 2 and is shown twice
    assert page1_offset[-1]["id"] == page2_offset[0]["id"] == 10
    # Keyset: page 2 starts cleanly at 11
    assert page2_cursor[0]["id"] == 11
