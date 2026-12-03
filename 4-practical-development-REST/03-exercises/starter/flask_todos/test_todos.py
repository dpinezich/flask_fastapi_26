"""Self-check for chapter 4, Flask variant (stretch): green = tasks 2–4 done.

In the starter the tests for the tasks are red, on purpose. Run (course venv active):
    python -m pytest              # all
    python -m pytest -k get       # task 2 only
    python -m pytest -k test_q    # task 3 only
    python -m pytest -k bulk      # task 4 only
"""
import pytest
from app import create_app


@pytest.fixture
def client():
    # In-memory DB per test: Flask-SQLAlchemy uses a StaticPool for it by itself
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    with app.test_client() as c:
        yield c


def create(client, title, **extra):
    r = client.post("/todos", json={"title": title, **extra})
    assert r.status_code == 201, r.get_data(as_text=True)
    return r.get_json()


def titles(response):
    return [t["title"] for t in response.get_json()]


# ── Task 2: GET /todos/<todo_id> ─────────────────────────────────────────
def test_get_todo_returns_the_todo(client):
    todo = create(client, "Buy milk", priority=2)
    r = client.get(f"/todos/{todo['id']}")
    assert r.status_code == 200
    assert r.get_json()["title"] == "Buy milk"
    assert r.get_json()["priority"] == 2


def test_get_unknown_todo_is_404(client):
    r = client.get("/todos/999")
    assert r.status_code == 404
    assert "999" in r.get_json()["detail"]


# ── Task 3: search filter ?q= ────────────────────────────────────────────
def test_q_is_case_insensitive_substring(client):
    create(client, "Buy milk")
    create(client, "Meet at the café")
    assert titles(client.get("/todos", query_string={"q": "MILK"})) == ["Buy milk"]
    assert titles(client.get("/todos", query_string={"q": "y mil"})) == ["Buy milk"]


def test_q_combines_with_done_filter(client):
    milk = create(client, "Buy milk")
    create(client, "Buy oat milk")
    create(client, "Buy bread")  # would show up without q
    client.patch(f"/todos/{milk['id']}", json={"done": True})
    r = client.get("/todos", query_string={"q": "milk", "done": "false"})
    assert titles(r) == ["Buy oat milk"]


def test_q_percent_is_a_normal_character(client):
    create(client, "Use the 50% discount")
    create(client, "Meet at the café")
    # without autoescape, % would be a wildcard and match everything
    assert titles(client.get("/todos", query_string={"q": "%"})) == ["Use the 50% discount"]


def test_q_sqlite_folds_only_ascii(client):
    """Teaching moment: SQLite only knows upper/lower case for ASCII letters."""
    create(client, "Meet at the café")
    assert titles(client.get("/todos", query_string={"q": "MEET"})) == ["Meet at the café"]
    assert titles(client.get("/todos", query_string={"q": "CAFÉ"})) == []


def test_q_empty_is_422(client):
    assert client.get("/todos", query_string={"q": ""}).status_code == 422


# ── Task 4: bulk done ────────────────────────────────────────────────────
def test_bulk_done_counts_only_existing_ids(client):
    a = create(client, "A")
    b = create(client, "B")
    r = client.post("/todos/bulk-done", json={"ids": [a["id"], b["id"], 999]})
    assert r.status_code == 200
    assert r.get_json() == {"updated": 2}
    assert [t["done"] for t in client.get("/todos").get_json()] == [True, True]


def test_bulk_done_empty_ids_is_422(client):
    assert client.post("/todos/bulk-done", json={"ids": []}).status_code == 422


# ── Base (already green in the starter): 404 and time zones ─────────────
def test_patch_and_delete_unknown_todo_is_404(client):
    assert client.patch("/todos/999", json={"done": True}).status_code == 404
    assert client.delete("/todos/999").status_code == 404


def test_due_at_is_stored_and_returned_as_utc(client):
    todo = create(client, "Appointment", due_at="2026-11-20T09:00:00+01:00")
    assert todo["due_at"] == "2026-11-20T08:00:00+00:00"
    assert todo["created_at"].endswith("+00:00")


def test_naive_due_at_is_422(client):
    r = client.post("/todos", json={"title": "No zone", "due_at": "2026-11-20T09:00:00"})
    assert r.status_code == 422
