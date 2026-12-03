"""Self-check for the exercise: run `pytest -q` in the starter folder.

In the starter the tests are red. Each task turns a few of them green;
the test names tell you which task a test belongs to. All green = done.
"""
from datetime import date, timedelta

import app as users_app
import pytest
from fastapi.testclient import TestClient

VALID = {"username": "ada", "email": "ada@example.com", "birthday": "1990-04-01"}


@pytest.fixture()
def client():
    users_app._users.clear()
    users_app._next_id = 1
    return TestClient(users_app.app)


def post(client, **changes):
    return client.post("/users", json={**VALID, **changes})


def error_fields(response) -> set[str]:
    """Field names from a 422: ["body", "email"] → "email"."""
    return {str(err["loc"][-1]) for err in response.json()["detail"]}


# ── Task 1: constraints ────────────────────────────────────────────────────
@pytest.mark.parametrize("username", ["ab", "a" * 21, "ada lovelace", "ada!"])
def test_task1_username_rejected(client, username):
    r = post(client, username=username)
    assert r.status_code == 422
    assert "username" in error_fields(r)


def test_task1_email_must_be_valid(client):
    r = post(client, email="bad")
    assert r.status_code == 422
    assert "email" in error_fields(r)


def test_task1_website_must_be_url(client):
    r = post(client, website="not a url")
    assert r.status_code == 422
    assert "website" in error_fields(r)


def test_task1_extra_fields_forbidden(client):
    r = post(client, is_admin=True)
    assert r.status_code == 422
    assert "is_admin" in error_fields(r)


# ── Task 2: birthday + computed field ─────────────────────────────────────
def test_task2_valid_user_without_age(client):
    r = post(client)
    assert r.status_code == 201, r.json()
    assert isinstance(r.json()["age"], int)


def test_task2_age_is_computed_from_birthday(client):
    born = date(date.today().year - 30, 1, 1)  # 1 January: birthday has already passed
    r = post(client, birthday=born.isoformat())
    assert r.status_code == 201, r.json()
    assert r.json()["age"] == 30


def test_task2_age_is_no_longer_an_input(client):
    r = post(client, age=36)
    assert r.status_code == 422


def test_task2_future_birthday_points_to_field(client):
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    r = post(client, birthday=tomorrow)
    assert r.status_code == 422
    assert ["body", "birthday"] in [err["loc"] for err in r.json()["detail"]]


# ── Task 3: normalise username ────────────────────────────────────────────
def test_task3_username_normalised(client):
    r = post(client, username="  Ada_L ")
    assert r.status_code == 201, r.json()
    assert r.json()["username"] == "ada_l"


# ── Task 4: OpenAPI metadata ──────────────────────────────────────────────
def test_task4_openapi_metadata(client):
    spec = client.get("/openapi.json").json()
    assert spec["info"].get("description")
    operation = spec["paths"]["/users"]["post"]
    assert operation.get("tags")
    assert operation.get("summary")
    fields = spec["components"]["schemas"]["UserIn"]["properties"]
    assert all("examples" in field for field in fields.values()), "a field is missing examples="
