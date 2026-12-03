# Exercise — Chapter 5: Tightening the schemas

**Duration:** about 20 minutes
**Goal:** Secure and document a loosely validated API using Pydantic features.

---

## Starting point

`starter/app.py` contains a minimal Users API. Right now **hardly anything** gets rejected:

- `username` accepts anything
- `email` is an arbitrary string
- `age` can be negative, and can contradict `birthday`
- `birthday` can be in the future
- `website` does not have to be a valid URL

---

## Task 0 — Swagger UI before (2 min)

In the course folder `flask-fastapi-en-<version>/`, course venv active:

```bash
cd 5-validation-serialisation-and-documentation/03-exercises/starter
uvicorn app:app --reload --port 5410
```

Open `http://127.0.0.1:5410/docs` and take a **screenshot** of `POST /users` and of the
`UserIn` schema (at the bottom under "Schemas"). Leave the app running: `--reload` picks up every change.

**Self-check:** The starter folder contains `test_users.py`. In a second terminal (same folder,
course venv active) run `pytest -q` after each task. At the start all 13 tests are red. The test
names tell you which task they belong to (`test_task1_…`); all green = done.

---

## Task 1 — Constraints

Add `Field(...)` constraints:

- `username`: 3–20 characters, only `a-z`, `0-9`, `_`, `-`
- `email`: `EmailStr` instead of `str`
- `website`: `HttpUrl | None`
- `UserIn` with `model_config = ConfigDict(extra="forbid")`

(We deal with `age` in task 2: it gets no constraints, it is removed
as an input field altogether.)

<details>
<summary>💡 Tip 1</summary>

`EmailStr`, `HttpUrl`, `ConfigDict` and `Field` all come from `pydantic`. The constraints go into
`Field(...)` as arguments, not into the type.

</details>

<details>
<summary>💡 Tip 2</summary>

```python
class UserIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=3, max_length=20, pattern=r"^[a-z0-9_-]+$")
    email: EmailStr
    ...
    website: HttpUrl | None = None
```

`model_config` belongs in the class, not in the instance. Give `UserOut` the same types.

</details>

---

## Task 2 — Birthday rule & computed field

Add a `@field_validator("birthday")` that ensures:

- `birthday <= today` (no birthday in the future)

> **Why not a `@model_validator`?** The rule concerns a **single** field. The
> `field_validator` attaches the error to that field (`"loc": ["body", "birthday"]`);
> a `model_validator` only reports `["body"]`, and the frontend cannot tell which
> input to highlight. `model_validator` is for rules across **several** fields.

Also replace the input field `age` with a `@computed_field` that calculates the
age from `birthday`. The client **no longer** sends `age`, but it still appears in
the response:

```python
from pydantic import computed_field

@computed_field
@property
def age(self) -> int:
    today = date.today()
    years = today.year - self.birthday.year
    if (today.month, today.day) < (self.birthday.month, self.birthday.day):
        years -= 1
    return years
```

> **Why compute instead of send?** An `age` input can contradict `birthday`,
> and every hard-coded `age`/`birthday` example in the docs
> goes stale after a year. Derived values do not belong in the input;
> `@computed_field` still makes them visible in serialisation and in the
> response's OpenAPI schema.

<details>
<summary>💡 Tip 1</summary>

A `field_validator` is a `@classmethod` that receives the value `v` and returns it. An error is a
plain `raise ValueError("…")`; FastAPI turns it into the 422.

</details>

<details>
<summary>💡 Tip 2</summary>

```python
@field_validator("birthday")
@classmethod
def _birthday_not_in_future(cls, v: date) -> date:
    if v > date.today():
        raise ValueError("birthday must not be in the future")
    return v
```

Then delete `age: int` from `UserIn` and paste the `@computed_field` from above into `UserIn`.
`UserOut` keeps `age: int`; `payload.model_dump()` includes the computed age.

</details>

---

## Task 3 — Field validator

Normalise `username` via `@field_validator("username", mode="before")`:

- Strip whitespace and enforce lowercase: `v.strip().lower()`
- With an `isinstance(v, str)` guard: return non-strings unchanged,
  so the normal type check reports the error

> **Why `mode="before"`?** The default (`mode="after"`) only runs **after**
> the field constraints: `"Ada_L"` then already fails the pattern
> `^[a-z0-9_-]+$` before your `.lower()` ever gets a turn. `mode="before"` runs
> on the raw input, **before** the constraints and also **before**
> `str_strip_whitespace` from the `model_config`. That is why the `.strip()`
> belongs **in the validator** here.

<details>
<summary>💡 Tip 1</summary>

Same signature as in task 2, just with `mode="before"` in the decorator. Because the value is still
raw, `v` may also be a number or `None`: type hint `v: object`.

</details>

<details>
<summary>💡 Tip 2</summary>

```python
@field_validator("username", mode="before")
@classmethod
def _normalise_username(cls, v: object) -> object:
    if isinstance(v, str):
        return v.strip().lower()
    return v
```

</details>

---

## Task 4 — OpenAPI metadata

Add:

- `FastAPI(title=, description=, version=, contact=)`
- Per endpoint: `tags=`, `summary=`, `description=`, `responses=`
- Per field: `description=` and at least one `examples=`

<details>
<summary>💡 Tip 1</summary>

App metadata goes into the `FastAPI(...)` call at the top, endpoint metadata into `@app.post(...)` and
`@app.get(...)`, field metadata into `Field(...)`. The slides "App metadata", "Endpoint metadata" and
"Field examples" show one pattern each.

</details>

<details>
<summary>💡 Tip 2</summary>

```python
@app.post(
    "/users",
    response_model=UserOut,
    status_code=201,
    tags=["users"],
    summary="Create a new user",
    responses={422: {"description": "Invalid payload"}},
)
```

And per field, e.g. `email: EmailStr = Field(description="Contact address", examples=["ada@example.com"])`.
The test checks that **every** field of `UserIn` has `examples=`.

</details>

---

## Task 5 — Swagger UI after

1. Reload `http://127.0.0.1:5410/docs`
2. Compare it with the screenshot from task 0
3. Write down 3 concrete improvements that Swagger UI now shows
4. Use "Try it out" to send a birthday in the future: where does the error point (`loc`)?

---

## Stretch goals

- Add an optional field `signup_at: datetime | None = None`: accept
  timestamps with any time zone offset (e.g. `2026-07-13T10:00:00+02:00`)
  and convert them to UTC in a `@field_validator`
- Add a `role` enum (`admin`, `user`, `guest`). What does Swagger UI show?
- Add a second example payload for `POST /users` (`Body(openapi_examples=...)`)
- Cross-field rule: `signup_at` must not be before `birthday`. Here
  `@model_validator(mode="after")` is the right tool; look at the `loc` in the 422

---

## Tips

- Pydantic has built-in types `EmailStr` and `HttpUrl`: just import them
- A red test shows the response body in its message: the `detail` tells you which field was rejected
- Sample solution with the same tests: `04-solutions/ch05_solution/`
