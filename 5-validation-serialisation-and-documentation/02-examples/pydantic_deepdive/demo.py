"""To run: a tour of the most important Pydantic v2 features.

    python demo.py      (in this example's folder, course venv active)

Note: `EmailStr` needs the `email-validator` package (extra `pydantic[email]`);
it is listed in the course requirements.txt.
"""
from datetime import date, datetime, timezone

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    HttpUrl,
    SecretStr,
    ValidationError,
    field_validator,
    model_validator,
)


# ── 1. Base model with Field constraints ────────────────────────────────────
class User(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    handle: str = Field(min_length=3, max_length=20, pattern=r"^[a-z0-9_-]+$")
    age: int = Field(ge=0, le=150)
    email: EmailStr
    website: HttpUrl | None = None
    password: SecretStr = Field(min_length=8)


# ── 2. ConfigDict: controlling strictness ───────────────────────────────────
class StrictUser(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        frozen=True,
    )
    name: str
    email: EmailStr


# ── 3. Field and model validators ───────────────────────────────────────────
class Profile(BaseModel):
    username: str
    birthday: date

    @field_validator("username")
    @classmethod
    def normalize_username(cls, v: str) -> str:
        v = v.strip().lower()
        if " " in v:
            raise ValueError("username cannot contain spaces")
        return v

    # Rule about ONE field → field_validator: the error points at "birthday"
    @field_validator("birthday")
    @classmethod
    def birthday_in_past(cls, v: date) -> date:
        if v > date.today():
            raise ValueError("birthday must be in the past")
        return v


class PasswordChange(BaseModel):
    new_password: str = Field(min_length=8)
    confirm: str

    # Rule across SEVERAL fields → model_validator: the error belongs to the whole model
    @model_validator(mode="after")
    def passwords_match(self) -> "PasswordChange":
        if self.new_password != self.confirm:
            raise ValueError("passwords do not match")
        return self


# ── 4. Serialisation ────────────────────────────────────────────────────────
class Post(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    published_at: datetime


def pretty(err: ValidationError) -> None:
    for e in err.errors():
        loc = ".".join(map(str, e["loc"])) or "(model)"
        print(f"  - {loc}: {e['msg']}")


if __name__ == "__main__":
    print("── Valid user ──────────────────────────────")
    user = User(name="Ada", handle="ada_l", age=36, email="ada@example.com", password="supersecure")
    print(user.model_dump_json(indent=2))

    print("\n── Password is masked in the repr ──────────")
    print(repr(user.password))
    print("Plain text:", user.password.get_secret_value())

    print("\n── Invalid user (incl. pattern error) ──────")
    try:
        User(name="", handle="Ada L!", age=-1, email="not-an-email", password="short")
    except ValidationError as e:
        pretty(e)

    print("\n── StrictUser rejects unknown fields ───────")
    try:
        StrictUser(name="Ada", email="ada@example.com", hack_me="lol")
    except ValidationError as e:
        pretty(e)

    print("\n── Profile with a birthday in the future ───")
    try:
        Profile(username="ada", birthday=date(2099, 1, 1))
    except ValidationError as e:
        pretty(e)

    print("\n── PasswordChange: fields do not match ─────")
    try:
        PasswordChange(new_password="supersecure", confirm="supersecret")
    except ValidationError as e:
        pretty(e)

    print("\n── Serialising from an ORM-like object ──")
    class PostRow:
        id = 1
        title = "Hello Pydantic"
        published_at = datetime(2026, 4, 21, 12, 0, tzinfo=timezone.utc)

    print(Post.model_validate(PostRow()).model_dump_json())
