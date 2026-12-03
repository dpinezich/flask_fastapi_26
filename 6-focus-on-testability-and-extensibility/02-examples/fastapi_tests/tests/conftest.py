"""Shared fixtures: a fresh repository per test via dependency override."""
import pytest
from app.main import app, get_repo
from app.repositories import InMemoryNoteRepository
from fastapi.testclient import TestClient


@pytest.fixture()
def client():
    # Fresh in-memory repo per test, via dependency_overrides instead of
    # resetting the singleton through private attributes. Exactly the pattern
    # the slides preach: override instead of touching global state.
    repo = InMemoryNoteRepository()
    app.dependency_overrides[get_repo] = lambda: repo
    # The context manager is optional here (no lifespan/startup events), but
    # used on purpose: once the app gets a lifespan you need it, otherwise
    # startup doesn't run and the engine/DB aren't initialised.
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
