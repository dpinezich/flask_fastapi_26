"""Self-check for the chapter 1 exercise (the same tests as in the starter). Run it in ch01_solution/:

    pytest -k healthz     # task 1
    pytest                # tasks 1 and 2: all 4 tests green = done
"""
import importlib.util
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

HERE = Path(__file__).parent


def _load(folder: str):
    """Loads <folder>/app.py under its own name (both files are called app.py)."""
    name = f"{folder}_app"
    spec = importlib.util.spec_from_file_location(name, HERE / folder / "app.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def flask_mod():
    return _load("hello_flask")


@pytest.fixture(scope="module")
def fastapi_mod():
    return _load("hello_fastapi")


def test_flask_healthz(flask_mod):
    resp = flask_mod.app.test_client().get("/healthz")
    assert resp.status_code == 200, "Task 1: GET /healthz is missing in hello_flask/app.py"
    assert resp.get_json() == {"status": "ok"}


def test_fastapi_healthz(fastapi_mod):
    resp = TestClient(fastapi_mod.app).get("/healthz")
    assert resp.status_code == 200, "Task 1: GET /healthz is missing in hello_fastapi/app.py"
    assert resp.json() == {"status": "ok"}


def test_flask_version(flask_mod):
    assert hasattr(flask_mod, "APP_NAME"), "Task 2: constant APP_NAME is missing in hello_flask/app.py"
    assert hasattr(flask_mod, "APP_VERSION"), "Task 2: constant APP_VERSION is missing"
    resp = flask_mod.app.test_client().get("/version")
    assert resp.status_code == 200, "Task 2: GET /version is missing in hello_flask/app.py"
    assert resp.get_json() == {"app": flask_mod.APP_NAME, "version": flask_mod.APP_VERSION}


def test_fastapi_version(fastapi_mod):
    assert hasattr(fastapi_mod, "APP_NAME"), "Task 2: constant APP_NAME is missing in hello_fastapi/app.py"
    assert hasattr(fastapi_mod, "APP_VERSION"), "Task 2: constant APP_VERSION is missing"
    resp = TestClient(fastapi_mod.app).get("/version")
    assert resp.status_code == 200, "Task 2: GET /version is missing in hello_fastapi/app.py"
    assert resp.json() == {"app": fastapi_mod.APP_NAME, "version": fastapi_mod.APP_VERSION}
