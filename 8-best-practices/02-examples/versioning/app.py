"""URL-versioned API with Deprecation headers on v1."""
from datetime import datetime, timezone

from fastapi import APIRouter, FastAPI, Response
from pydantic import BaseModel


class NoteV1(BaseModel):
    id: int
    text: str


class NoteV2(BaseModel):
    id: int
    title: str
    body: str


v1 = APIRouter(prefix="/v1", tags=["v1 (deprecated)"])
v2 = APIRouter(prefix="/v2", tags=["v2"])


@v1.get("/notes", response_model=list[NoteV1])
def list_v1(response: Response):
    # RFC 9745: Structured Field Date = @ + Unix timestamp (1 Jan 2027)
    response.headers["Deprecation"] = "@1798761600"
    # RFC 8594: classic HTTP date (1 Jul 2027 is a Thursday)
    response.headers["Sunset"] = "Thu, 01 Jul 2027 00:00:00 GMT"
    response.headers["Link"] = '</v2/notes>; rel="successor-version"'
    return [NoteV1(id=1, text="legacy flat text")]


@v2.get("/notes", response_model=list[NoteV2])
def list_v2():
    return [NoteV2(id=1, title="title", body="rich body")]


app = FastAPI(title="Versioned API", version="2.0.0")
app.include_router(v1)
app.include_router(v2)


@app.get("/health")
def health():
    return {"ok": True, "ts": datetime.now(timezone.utc).isoformat()}
