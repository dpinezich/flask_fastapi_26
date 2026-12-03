"""Test both upload apps with the same cases.

Start (in this example's folder):
    pytest -q
"""
from urllib.parse import unquote

import fastapi_app
import flask_app
import pytest
from fastapi.testclient import TestClient

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100


@pytest.fixture(params=["fastapi", "flask"])
def post(request):
    """Returns a function post(files, data) -> (status, json) for the given framework."""
    if request.param == "fastapi":
        client = TestClient(fastapi_app.app)

        def _post(files, data=None):
            r = client.post("/files", files=files, data=data or {})
            return r.status_code, r.json(), client
    else:
        client = flask_app.app.test_client()

        def _post(files, data=None):
            from io import BytesIO

            form = dict(data or {})
            for field, (name, content, ctype) in files.items():
                form[field] = (BytesIO(content), name, ctype)
            r = client.post("/files", data=form, content_type="multipart/form-data")
            return r.status_code, r.get_json(), client

    return _post


def test_png_upload_and_download(post):
    status, body, client = post({"file": ("logo.png", PNG, "image/png")}, {"description": "Logo"})
    assert status == 201
    assert body["size"] == len(PNG)
    assert body["description"] == "Logo"

    r = client.get(f"/files/{body['id']}")
    assert r.status_code == 200
    data = r.content if hasattr(r, "content") else r.data
    assert data == PNG


def test_wrong_type_is_rejected(post):
    status, _, _ = post({"file": ("x.exe", b"MZ", "application/octet-stream")})
    assert status == 415


def test_fake_png_is_rejected(post):
    # Content-Type claims PNG, the content is not
    status, _, _ = post({"file": ("fake.png", b"not a png", "image/png")})
    assert status == 415


def test_too_large(post):
    big = b"a" * (1024 * 1024 + 1)
    status, _, _ = post({"file": ("big.txt", big, "text/plain")})
    assert status == 413


@pytest.mark.parametrize("name", ["../../etc/passwd", "..\\..\\win.ini"])
def test_path_in_filename_is_stripped(post, name):
    status, body, _ = post({"file": (name, b"hi", "text/plain")})
    assert status == 201
    assert "/" not in body["filename"]
    assert "\\" not in body["filename"]
    assert body["filename"] in ("passwd", "etc_passwd", "win.ini")


def test_download_with_non_ascii_filename(post):
    # HTTP headers are latin-1: a naive Content-Disposition header turns this into a 500
    status, body, client = post({"file": ("Übersicht – März.txt", b"hi", "text/plain")})
    assert status == 201

    r = client.get(f"/files/{body['id']}")
    assert r.status_code == 200
    header = r.headers["Content-Disposition"]
    assert header.startswith("attachment;")
    header.encode("ascii")  # the fallback name is ASCII, the original sits URL-encoded in filename*
    if "filename*=" in header:  # FastAPI app; Flask already reduces the name to ASCII on upload
        assert unquote(header.split("filename*=UTF-8''")[1]) == body["filename"]
