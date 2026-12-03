"""Integration tests for /notes/search through the TestClient."""


def _seed(client):
    client.post("/notes", json={"title": "Shopping", "body": "milk, bread"})
    client.post("/notes", json={"title": "Holiday", "body": "book flights to Zurich"})
    client.post("/notes", json={"title": "Work", "body": "review PRs"})


def test_search_returns_matching_notes(client):
    _seed(client)
    r = client.get("/notes/search", params={"q": "Zurich"})
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 1
    assert data[0]["title"] == "Holiday"


def test_search_case_insensitive_via_http(client):
    _seed(client)
    r = client.get("/notes/search", params={"q": "SHOPPING"})
    assert r.status_code == 200
    assert len(r.json()) == 1


def test_search_blank_returns_422(client):
    _seed(client)
    r = client.get("/notes/search", params={"q": "   "})
    assert r.status_code == 422
    assert "blank" in r.json()["detail"]


def test_search_missing_q_returns_422(client):
    r = client.get("/notes/search")
    assert r.status_code == 422
