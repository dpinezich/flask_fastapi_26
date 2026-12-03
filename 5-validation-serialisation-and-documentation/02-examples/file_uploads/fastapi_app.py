"""File uploads with FastAPI: UploadFile + Form, validated and size-limited.

Start (in this example's folder):
    uvicorn fastapi_app:app --reload --port 5402
Try it out:
    http://127.0.0.1:5402/docs  → POST /files → "Try it out" → choose a file
    curl -F "file=@logo.png" -F "description=Company logo" http://127.0.0.1:5402/files

Needs `python-multipart` (listed in requirements.txt). Without the package,
FastAPI aborts at startup with a clear error message.
"""
import unicodedata
from typing import Annotated
from urllib.parse import quote
from uuid import uuid4

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel

MAX_BYTES = 1 * 1024 * 1024  # 1 MiB, deliberately small for the demo
CHUNK = 64 * 1024

# Allowed types with their "magic bytes" (the first bytes of the file).
# The Content-Type in the request is only a claim made by the client.
ALLOWED = {
    "image/png": b"\x89PNG\r\n\x1a\n",
    "image/jpeg": b"\xff\xd8\xff",
    "application/pdf": b"%PDF-",
    "text/plain": b"",  # text has no signature
}

app = FastAPI(title="Upload demo")


class StoredFile(BaseModel):
    id: str
    filename: str
    content_type: str
    size: int
    description: str


# In-memory storage: enough for the demo, in production use object storage (S3 & co.)
_files: dict[str, tuple[StoredFile, bytes]] = {}


def clean_filename(name: str | None) -> str:
    """Keep only the last part of the client filename, whether separated by / or \\.

    Never use the client filename as a path: "../../etc/passwd" and
    "..\\..\\win.ini" become "passwd" and "win.ini".
    """
    name = (name or "").replace("\\", "/").rsplit("/", 1)[-1].strip()
    return name if name not in ("", ".", "..") else "upload"


def content_disposition(filename: str) -> str:
    """Header value for the download, also for names like "Übersicht.png".

    HTTP headers are latin-1: non-ASCII names go URL-encoded into
    `filename*=UTF-8''…` (RFC 6266); `filename="…"` gets an ASCII fallback
    for old clients.
    """
    ascii_name = unicodedata.normalize("NFKD", filename).encode("ascii", "ignore").decode()
    ascii_name = "".join(c if c.isprintable() and c not in '"\\' else "_" for c in ascii_name)
    return f"attachment; filename=\"{ascii_name or 'download'}\"; filename*=UTF-8''{quote(filename)}"


async def read_limited(upload: UploadFile, limit: int) -> bytes:
    """Reads the file in chunks and aborts as soon as the limit is exceeded."""
    data = bytearray()
    while chunk := await upload.read(CHUNK):
        data += chunk
        if len(data) > limit:
            raise HTTPException(413, f"File larger than {limit // 1024} KiB")
    return bytes(data)


@app.post("/files", response_model=StoredFile, status_code=201)
async def upload_file(
    file: Annotated[UploadFile, File(description="The file to upload")],
    description: Annotated[str, Form(max_length=200)] = "",
) -> StoredFile:
    if file.content_type not in ALLOWED:
        raise HTTPException(415, f"Type {file.content_type!r} not allowed")

    data = await read_limited(file, MAX_BYTES)
    if not data.startswith(ALLOWED[file.content_type]):
        raise HTTPException(415, "Content does not match the declared type")

    meta = StoredFile(
        id=uuid4().hex,
        filename=clean_filename(file.filename),
        content_type=file.content_type,
        size=len(data),
        description=description,
    )
    _files[meta.id] = (meta, data)
    return meta


@app.post("/files/batch", response_model=list[StoredFile], status_code=201)
async def upload_many(files: list[UploadFile]) -> list[StoredFile]:
    """Multiple files in the same field: `-F files=@a.txt -F files=@b.txt`."""
    return [await upload_file(file=f, description="") for f in files]


@app.get("/files/{file_id}")
def download_file(file_id: str) -> Response:
    if file_id not in _files:
        raise HTTPException(404, "File not found")
    meta, data = _files[file_id]
    return Response(
        content=data,
        media_type=meta.content_type,
        headers={"Content-Disposition": content_disposition(meta.filename)},
    )
