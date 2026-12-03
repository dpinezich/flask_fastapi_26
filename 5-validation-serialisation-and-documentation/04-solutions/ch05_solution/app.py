"""Sample solution — strict validation and rich OpenAPI docs for the Users API.

Start (in this solution's folder):
    uvicorn app:app --reload --port 5411
"""
from datetime import date, datetime, timezone

from fastapi import Body, FastAPI, HTTPException, status
from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    HttpUrl,
    computed_field,
    field_validator,
)

app = FastAPI(
    title="Users API",
    version="1.0.0",
    description="Demonstrates tight Pydantic validation and rich OpenAPI metadata.",
    contact={"name": "Course Team", "email": "kurs@example.com"},
    openapi_tags=[
        {"name": "users", "description": "Create and retrieve users."},
    ],
)


class UserIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    username: str = Field(
        ...,
        min_length=3,
        max_length=20,
        pattern=r"^[a-z0-9_-]+$",
        description="Lowercase letters, digits, underscore or hyphen (3–20).",
        examples=["ada", "alan_t", "grace-hopper"],
    )
    email: EmailStr = Field(..., examples=["ada@example.com"])
    birthday: date = Field(..., examples=["1815-12-10"])
    website: HttpUrl | None = Field(default=None, examples=["https://ada.example.com"])

    @field_validator("username", mode="before")
    @classmethod
    def _normalise_username(cls, v: object) -> object:
        # mode="before": runs BEFORE the Field constraints (pattern!) and BEFORE
        # str_strip_whitespace, which is why we strip here ourselves.
        if isinstance(v, str):
            return v.strip().lower()
        return v  # pass non-strings through unchanged → normal type check applies

    # Rule about ONE field → field_validator: the 422 points at ["body", "birthday"].
    # model_validator only for cross-field rules (its error only has ["body"]).
    @field_validator("birthday")
    @classmethod
    def _birthday_not_in_future(cls, v: date) -> date:
        if v > date.today():
            raise ValueError("birthday must not be in the future")
        return v

    # age is NOT sent by the client but derived from birthday,
    # so it can never contradict it and the docs examples never go stale.
    @computed_field(description="Age in years, derived from birthday.")
    @property
    def age(self) -> int:
        today = date.today()
        years = today.year - self.birthday.year
        if (today.month, today.day) < (self.birthday.month, self.birthday.day):
            years -= 1
        return years


class UserOut(BaseModel):
    id: int
    username: str
    email: EmailStr
    age: int
    birthday: date
    website: HttpUrl | None
    created_at: datetime


_users: dict[int, UserOut] = {}
_next_id = 1


@app.post(
    "/users",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    tags=["users"],
    summary="Create a new user",
    description="Creates a user. Username is normalised to lowercase.",
    responses={422: {"description": "Invalid payload"}},
)
def create_user(
    payload: UserIn = Body(
        openapi_examples={
            "ada": {
                "summary": "Ada Lovelace (full payload)",
                "value": {
                    "username": "ada",
                    "email": "ada@example.com",
                    "birthday": "1990-04-01",
                    "website": "https://ada.example.com",
                },
            },
            "minimal": {
                "summary": "Minimal valid payload",
                "value": {
                    "username": "alan",
                    "email": "alan@example.com",
                    "birthday": "2000-04-01",
                },
            },
        },
    ),
):
    global _next_id
    uid = _next_id
    _next_id += 1
    out = UserOut(id=uid, created_at=datetime.now(timezone.utc), **payload.model_dump(mode="json"))
    _users[uid] = out
    return out


@app.get(
    "/users/{user_id}",
    response_model=UserOut,
    tags=["users"],
    summary="Fetch a user",
    responses={404: {"description": "User not found"}},
)
def get_user(user_id: int):
    if user_id not in _users:
        raise HTTPException(404, "User not found")
    return _users[user_id]
