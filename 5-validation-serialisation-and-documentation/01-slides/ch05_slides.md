---
layout: cover
title: "Ch05 — Validation & Docs"
controls: false
fonts:
  sans: Lato
  mono: JetBrains Mono
  weights: '300,400,700,900'
---

# Validation, Serialisation & Docs

**Modern Python APIs — Day 2, Chapter 5**

---
class: denser
---

# Welcome back

**Day 1 in review:**

- Framework choice justified (Flask vs. FastAPI)
- Layered architecture (router → service → repository)
- Async vs. sync — *"when you are waiting on I/O"*
- CRUD APIs in both frameworks

**Day 2 — maturity & production:**

| Ch. | Topic |
|---|---|
| 5 | **Validation, Serialisation & Docs** ← now |
| 6 | Tests & Dependency Injection |
| 7 | Benchmarking & Scaling |
| 8 | Production: Logs, Auth, CI/CD |

**Your requested topics** from yesterday's vote come in the buffers at the end of chapters 6 and 7.

---

# Today's focus

## Schemas, Pydantic v2, OpenAPI, Swagger UI.

> 📌 **Domain note:** In this chapter we work with **User** and
> **Booking**. Their fields (email, date of birth, date range) suit a
> validation deep dive better than the lean notes/todos.
> From chapter 6 onwards we continue with the notes API.

---
class: dense
---

# Why validation?

**A day without validation:**
```
POST /users {"name": "", "age": -3, "email": "not-an-email"}
→ 201 Created  (oh no)
```

**A day with validation:**
```
POST /users {"name": "", "age": -3, "email": "not-an-email"}
→ 422 Unprocessable Entity
  {
    "detail": [
      {"loc": ["name"], "msg": "min_length 1"},
      {"loc": ["age"], "msg": "must be >= 0"},
      {"loc": ["email"], "msg": "not a valid email"}
    ]
  }
```

> Error format **simplified** here; the real 422 format comes at the end of the chapter.

---

# Validation flow in FastAPI

```mermaid
flowchart LR
    C[Client<br/>POST /users] --> P{Pydantic<br/>model_validate}
    P -->|❌ constraint violation| E[422<br/>structured errors]
    P -->|✅ valid| H[Handler<br/>gets typed object]
    H --> S[(Service /<br/>Storage)]
    H --> R[201 Created]
    style P fill:#fff3e0,stroke:#f57c00
    style E fill:#ffebee,stroke:#c62828
    style R fill:#e8f5e9,stroke:#2e7d32
```

> Validation runs **before** the handler, so business logic only gets clean data. Error messages are **structured** (per field), not free-form strings.

---

# Why documentation?

For client developers:

- "Which endpoints exist?"
- "Which fields are required?"
- "Which status codes come back when?"
- "What does the JSON look like?"

**Without docs** → Slack DMs, guessing games, legacy bugs.
**With OpenAPI** → Swagger UI, generated clients, contract tests.

> **Pydantic + FastAPI = validation + docs in one step.**

---

# Pydantic v2

**Installation:** already in `requirements.txt`.

```python {1|3-4|5|6-7}
from pydantic import BaseModel, Field, EmailStr

class User(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    age: int = Field(ge=0, le=150)
    email: EmailStr
    bio: str | None = None
```

- **Type hints** = specification
- **`Field`** = constraints + metadata
- **`| None`** = nullable; a field only becomes **optional** with a default (`= None`)

---

# Pydantic v2 — installation pitfalls

- **`EmailStr` needs an extra:**
  ```bash
  pip install "pydantic[email]"
  # or directly: pip install email-validator
  ```
  If the package is missing, the **import** fails, not just the request.

- **`HttpUrl` in Pydantic v2** returns a `Url` object, not `str`:
  ```python
  u: HttpUrl
  str(u)      # → "https://example.com/"  (normalised!)
  ```

- **`model_config = ConfigDict(...)`** instead of `class Config:` (v1 syntax).

- **Rust backend:** Pydantic v2 is **5–50× faster** than v1, which makes the upgrade worthwhile.

> **Migration tip:** `bump-pydantic` (official codemod) converts v1 → v2 automatically for typical patterns.

---

# Common constraints

| Constraint | Valid for | Example |
|------------|-----------|----------|
| `min_length`, `max_length` | str, list, set, dict | `Field(min_length=1, max_length=80)` |
| `ge`, `gt`, `le`, `lt` | int, float, Decimal | `Field(ge=0, le=150)` |
| `pattern` | str | `Field(pattern=r"^[A-Za-z]+$")` |
| `multiple_of` | int, float | `Field(multiple_of=5)` |
| `decimal_places` | Decimal | `Field(decimal_places=2)` |

> Constraints are **mirrored** in OpenAPI and shown in Swagger UI.

---

# Special types & `Annotated`

```python
from typing import Annotated
from pydantic import (
    Field,
    EmailStr, HttpUrl, IPvAnyAddress, SecretStr, UUID4,
    PositiveInt, NonNegativeInt,
)

Age = Annotated[int, Field(ge=0, le=150)]          # reusable type
Username = Annotated[str, Field(min_length=3, pattern=r"^[a-z0-9_-]+$")]
```

```python
# Examples
email: EmailStr             # ⚠ needs an extra: pip install "pydantic[email]"
site: HttpUrl
ip: IPvAnyAddress
token: SecretStr            # masked in logs / repr
id: UUID4
hits: NonNegativeInt        # >= 0
age: Age                    # Annotated type from above
```

---

# Defaults & optional fields

```python
class Post(BaseModel):
    title: str
    body: str = ""                   # default literal
    tags: list[str] = []             # ⚠ mutable default — ok in Pydantic
    slug: str | None = None          # optional
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
```

- **Mutable defaults** are **safe** in Pydantic (copy per instance)
- `default_factory` for dynamic defaults
- `| None` only means **nullable**; a field only becomes **optional** (may be omitted) with a default (`= None`)

---
class: dense
---

# `ConfigDict` — controlling behaviour

```python
from pydantic import BaseModel, ConfigDict

class StrictUser(BaseModel):
    model_config = ConfigDict(
        extra="forbid",       # unknown fields -> 422
        str_strip_whitespace=True,
        frozen=True,          # immutable after creation
    )

    name: str
    age: int
```

Important options:

- `extra`: `"ignore"` (default), `"allow"`, `"forbid"`
- `str_strip_whitespace`: True
- `from_attributes`: True (for ORM objects → Pydantic)
- `frozen`: True (hashable, immutable)

---
class: denser
---

# Field validators

When constraints are not enough:

```python
from pydantic import BaseModel, field_validator

class User(BaseModel):
    username: str

    @field_validator("username")
    @classmethod
    def normalize(cls, v: str) -> str:
        v = v.strip().lower()
        if " " in v:
            raise ValueError("username cannot contain spaces")
        return v
```

- The default is `mode="after"`: runs **after** the field constraints
- `mode="before"` runs on the raw input, **before** constraints and `str_strip_whitespace` (needed e.g. for normalising before a pattern check)
- `raise ValueError` → Pydantic generates a 422 error
- Can **transform** the value

---
class: denser
---

# Model validators

Across **several fields**:

```python
from pydantic import model_validator

class PasswordChange(BaseModel):
    new_password: str = Field(min_length=8)
    confirm: str

    @model_validator(mode="after")
    def match(self) -> "PasswordChange":
        if self.new_password != self.confirm:
            raise ValueError("passwords do not match")
        return self
```

- `mode="after"`: fields are already parsed
- `mode="before"`: raw input dict
- Don't forget to return `self`
- **Only for cross-field rules:** the error has `loc` = `["body"]`, without a field name.
  A single-field rule (e.g. `birthday <= today`) belongs in a `field_validator`.

---

# Demo — `pydantic_deepdive`

Everyone joins in, from the course folder, course venv active:

```bash
cd 5-validation-serialisation-and-documentation/02-examples/pydantic_deepdive
python demo.py
```

What to look for:

- Valid user → JSON; `SecretStr` stays masked in the `repr`
- Invalid user → **all** errors at once, one per field
- `extra="forbid"` → `hack_me: Extra inputs are not permitted`
- `field_validator` → error on `birthday` · `model_validator` → error on the whole model

<div class="badge badge-do">✍️ Your turn · 7 min</div>

---

# Request vs. response models

**One model for input and output?** A classic trap.

```python
class UserIn(BaseModel):          # input — client sends
    email: EmailStr
    password: SecretStr

class UserOut(BaseModel):         # output — server responds
    id: int
    email: EmailStr
    created_at: datetime

class UserPatch(BaseModel):       # PATCH — everything optional
    model_config = ConfigDict(extra="forbid")
    email: EmailStr | None = None
```

> **Rule:** Three models per resource: **In · Out · Patch**.

---

# Why three models?

- **Security**
  The output model must **never** contain `password`, `password_hash`, `api_key`.

- **Defaults differ**
  In `In`, `id` is unknown · in `Out`, `id` is required · in `Patch`, everything is optional.

- **OpenAPI docs stay clean**
  Swagger UI shows separate schemas for request & response, so the client generates the right types.

- **Validation rules diverge**
  `Patch` allows partial data · `In` enforces required fields · `Out` has guaranteed valid data (from the DB).

- **An audit trail becomes possible**
  Fields like `created_at`, `updated_by` belong only in `Out`, never in the input.

> **DRY temptation:** One master model with `Optional[...]` everywhere saves code, but breaks all five points above.

---

# Serialisation

**In FastAPI** this happens automatically via `response_model`:

```python
@router.get("/users/{user_id}", response_model=UserOut)
def get_user(user_id: int):
    user = user_service.get(user_id)  # SQLAlchemy object
    return user                        # FastAPI converts → UserOut JSON
```

For this to work:

```python
class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)   # !
    id: int
    email: str
```

---
class: dense
---

# OpenAPI

**OpenAPI** = YAML/JSON specification for REST APIs.

```yaml
openapi: 3.1.0
info:
  title: Todos API
  version: 1.0.0
paths:
  /todos:
    post:
      summary: Create a todo
      requestBody: { ... }
      responses:
        '201': { ... }
        '422': { ... }
components:
  schemas:
    TodoIn: { ... }
    TodoOut: { ... }
```

**FastAPI generates this spec automatically**, available at `/openapi.json`.

---

# Swagger UI

Available at **`/docs`** by default.

**What does it give you?**

- Interactive browser docs
- "Try it out": send a request directly from the browser
- Live response examples
- Auth setup in the UI (Bearer, API key)

**Ideal for:**
- Onboarding new team members
- Frontend-backend communication
- Manual testing

---

# ReDoc

Available at **`/redoc`** by default.

**Difference from Swagger:**

- Reader-friendly, more like documentation
- No "Try it out"
- Very good for **stakeholder presentations**
- Print-friendly (via browser print; built-in PDF export is a paid Redocly feature)

> **Team convention:** Swagger UI for developers, ReDoc for the public.

---

# Demo — Swagger UI live

```bash
cd 5-validation-serialisation-and-documentation/02-examples/fastapi_docs_custom
uvicorn app:app --reload --port 5401
```

Open `http://127.0.0.1:5401/docs` and try it yourself:

1. `POST /bookings` → **Try it out** → example "family" → **Execute** → 201
2. Set `check_out` before `check_in` → 422, read the error in the response body
3. Expand **Schemas** at the bottom: constraints (`guests` 1–8), descriptions, examples
4. `/redoc` and `/openapi.json` alongside: the same spec, three views

<div class="badge badge-do">✍️ Your turn · 8 min</div>

---
class: denser
---

# App metadata

```python
import inspect
from fastapi import FastAPI

app = FastAPI(
    title="Todos API",
    version="1.0.0",
    description=inspect.cleandoc("""
        Todo management API for internal tooling.

        Features:
        - CRUD for todos
        - Filter via `priority` and `done`
        - Bulk operations
    """),
    terms_of_service="https://example.com/tos",
    contact={
        "name": "Platform Team",
        "email": "platform@example.com",
    },
    license_info={"name": "Proprietary"},
)
```

> `inspect.cleandoc` removes the indentation. Without it, Swagger UI renders the text as a code block (Markdown: 4 spaces = code).

---

# Endpoint metadata

```python
@router.post(
    "/todos",
    response_model=TodoOut,
    status_code=201,
    tags=["todos"],
    summary="Create a new todo",
    description=inspect.cleandoc("""
        Creates a todo and returns the stored record (with id, timestamps).

        The `priority` field defaults to 3 (medium).
    """),
    response_description="The created todo",
    responses={
        409: {"description": "Duplicate title (unique per user)"},
    },
)
def create_todo(payload: TodoIn): ...
```

---

# Tags for grouping

```python
app = FastAPI(
    openapi_tags=[
        {"name": "todos", "description": "Manage your todos."},
        {"name": "users", "description": "User accounts and auth."},
        {"name": "health", "description": "Readiness and liveness probes."},
    ]
)

@router.get("/healthz", tags=["health"])
def healthz(): ...

@router.post("/todos", tags=["todos"])
def create_todo(...): ...
```

→ Swagger UI groups endpoints into sections.

---

# Field examples

```python
class TodoIn(BaseModel):
    title: str = Field(
        ...,
        min_length=1,
        max_length=120,
        description="Short descriptive title",
        examples=["Buy groceries", "Finish Q3 report"],
    )
    priority: int = Field(
        default=3,
        ge=1,
        le=5,
        description="Priority from 1 (low) to 5 (critical)",
        examples=[1, 3, 5],
    )
```

→ Swagger UI shows the **first** value as the example payload. A dropdown with several examples is only available via `Body(openapi_examples=…)`, coming up shortly.

---
class: denser
---

# Multiple examples

```python
from fastapi import Body

@router.post("/todos")
def create_todo(
    payload: TodoIn = Body(
        openapi_examples={
            "simple": {
                "summary": "Minimal valid payload",
                "value": {"title": "Buy milk"},
            },
            "full": {
                "summary": "All fields filled",
                "value": {
                    "title": "Release v2.0",
                    "priority": 5,
                    "due_at": "2026-06-01T09:00:00Z",
                    "done": False,
                },
            },
        },
    ),
):
    ...
```

---

# Validation errors — the standard format

```json
HTTP 422 Unprocessable Entity

{
  "detail": [
    {
      "type": "greater_than_equal",
      "loc": ["body", "priority"],
      "msg": "Input should be greater than or equal to 1",
      "input": 0
    }
  ]
}
```

- Highly structured: the client can display field errors precisely
- `loc` = path in the request body (for nested objects)
- `type` = machine-readable error code

---
class: dense
---

# Custom error responses

When the standard 422 does not fit:

```python
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

@app.exception_handler(RequestValidationError)
async def friendly_validation_handler(request, exc):
    return JSONResponse(
        status_code=422,
        content={
            "error": "ValidationError",
            "fields": {".".join(map(str, e["loc"][1:])): e["msg"]
                       for e in exc.errors()},
        },
    )
```

> `loc[1:]` gives the field name (`"birthday"`) as long as single-field rules live in a `field_validator`. Errors from a `model_validator` only have `["body"]` → empty key.

---

# Key takeaways

- **Pydantic v2** is the core: constraints, validators, configs
- **Three models per resource:** In · Out · Patch
- **FastAPI + Pydantic** = validation **and** OpenAPI in one
- **Swagger UI** is the best onboarding tool
- **Maintaining metadata** pays off: tags, examples, descriptions
- Flask needs **extensions** for OpenAPI (Flask-Smorest, see annex)

---

# Exercise — 20 minutes

See `03-exercises/ch05_exercise.md`, starter in `03-exercises/starter/` (port 5410).

You get an existing `UserOut`/`UserIn` family with **little** validation. Your task:

0. Start the starter, look at Swagger UI **before** (screenshot)
1. Add constraints: `email`, `username` pattern, `website`
2. Check `birthday <= today` with a `@field_validator` and replace the input field `age` with a `@computed_field`
3. Normalise `username` with a `@field_validator(mode="before")`
4. Add `description` and `examples` per field, metadata per endpoint
5. Swagger UI **after**: write down 3 improvements

**Self-check:** `pytest -q` in the starter folder after each task. All 13 tests green = done.

<div class="badge badge-do">✍️ Your turn · 20 min</div>

---
layout: section
---

# 🎁 Annex — Bonus topics

*If there is time left after the exercise, otherwise for reading later.*

Field aliases (snake_case ↔ camelCase) · Flask: OpenAPI add-ons · File uploads (`02-examples/file_uploads/`)

---

# Field aliases — Python snake_case ↔ JSON camelCase

```python
from pydantic import BaseModel, Field, ConfigDict

class TodoOut(BaseModel):
    model_config = ConfigDict(validate_by_name=True, serialize_by_alias=True)

    id: int
    created_at: datetime = Field(alias="createdAt")
    due_at: datetime | None = Field(default=None, alias="dueAt")
```

Sends & receives:
```json
{ "id": 1, "createdAt": "2026-01-15T09:00:00Z", "dueAt": null }
```

---

# Field aliases — what to watch out for

- Python code stays **Pythonic** (snake_case)
- The JSON API follows **frontend conventions** (camelCase)
- `validate_by_name=True` → when **reading**, both the alias **and** the Python name work
- `serialize_by_alias=True` → when **writing** (`model_dump()`, `model_dump_json()`), always the alias
- Both exist since **Pydantic 2.11**; before that, the first was called `populate_by_name=True`, and
  without the second every `model_dump()` needed `by_alias=True`
- In FastAPI, `response_model_by_alias=True` is already the **default**, so responses use the aliases automatically

---

# Field aliases — globally with `alias_generator`

**Globally via `alias_generator`:**

```python
from pydantic.alias_generators import to_camel

class Base(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        validate_by_name=True,
        serialize_by_alias=True,     # Pydantic ≥ 2.11
    )

class TodoOut(Base):
    created_at: datetime     # → serialised as "createdAt"
    due_at: datetime | None  # → serialised as "dueAt"
```

> **Pitfall without `serialize_by_alias`:** If you forget `by_alias=True` on `model_dump()`, you send **snake_case** to the frontend: a silent mismatch that only shows up in the browser. `serialize_by_alias=True` in the base class closes the trap.

---

# Flask — OpenAPI add-ons

**Natively:** Flask does not provide an OpenAPI spec.

**Best options:**

- **Flask-Smorest**: based on apispec + marshmallow, well integrated
- **apispec + flask-apispec**: more flexible, more setup
- **Connexion**: spec-first (YAML → code)

---

# Flask — OpenAPI add-ons

Example (Flask-Smorest):
```python
from flask_smorest import Api, Blueprint

blp = Blueprint("todos", __name__, url_prefix="/todos",
                description="Todo operations")

@blp.route("/")
class Todos(MethodView):
    @blp.arguments(TodoSchema)
    @blp.response(201, TodoSchema)
    def post(self, data): ...
```

---

# File uploads in FastAPI

```python {all|1-2|3|5-6|all}
@app.post("/files", status_code=201)
async def upload_file(
    file: Annotated[UploadFile, File(description="The file")],
    description: Annotated[str, Form(max_length=200)] = "",
) -> StoredFile:
    data = await read_limited(file, MAX_BYTES)
    ...
```

- `UploadFile` = file object with `filename`, `content_type`, `async read()`
- `Form()` instead of a JSON body: uploads arrive as `multipart/form-data`
- A file **and** a JSON body in the same request does not work, so metadata goes in form fields
- Needs `python-multipart`; Swagger UI then shows a file button

---
class: denser
---

# Validating uploads

File uploads are input like any other, just bigger and more dangerous.

| Check | Why |
|---|---|
| **Type whitelist** (415) | Only what you actually process |
| Check **magic bytes** | `Content-Type` is only a claim made by the client |
| **Limit the size** (413) | Count while reading, not after `await file.read()` |
| **Sanitise the filename** | `../../etc/passwd` must never become a path |
| **Storage location** | Object storage instead of a web server directory |

```python
async def read_limited(upload: UploadFile, limit: int) -> bytes:
    data = bytearray()
    while chunk := await upload.read(64 * 1024):
        data += chunk
        if len(data) > limit:
            raise HTTPException(413, "File too large")
    return bytes(data)
```

---

# File uploads in Flask

```python
app.config["MAX_CONTENT_LENGTH"] = 1 * 1024 * 1024   # Werkzeug → 413

@app.post("/files")
def upload_file():
    file = request.files.get("file")          # file fields
    description = request.form.get("description", "")   # regular fields
    if file.mimetype not in ALLOWED:
        return jsonify(detail="Type not allowed"), 415
    name = secure_filename(file.filename)
    ...
```

| | FastAPI | Flask |
|---|---|---|
| File | `UploadFile` parameter | `request.files` |
| Size limit | count yourself | `MAX_CONTENT_LENGTH` |
| Filename | sanitise yourself | `secure_filename()` |
| Docs | upload button in Swagger UI | — |

---
layout: end
---

# Next up: Chapter 6

## Testability & Extensibility

> _"If you can't test it, you can't change it."_
