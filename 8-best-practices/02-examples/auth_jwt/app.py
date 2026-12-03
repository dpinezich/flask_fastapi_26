"""Minimal OAuth2 password + JWT demo.

The user store is in-memory — replace it with a real DB in production.
"""
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel

# >= 32 bytes, otherwise PyJWT warns (InsecureKeyLengthWarning) — in production
# load it from the environment, never commit it.
SECRET = "dev-only-secret-0123456789abcdef-not-for-prod"  # nosec: demo only
ALGO = "HS256"
TTL_MINUTES = 15

oauth2 = OAuth2PasswordBearer(tokenUrl="token")

USERS: dict[str, dict] = {
    "alice": {
        "username": "alice",
        "password_hash": bcrypt.hashpw(b"wonderland", bcrypt.gensalt()),
    },
}

app = FastAPI(title="JWT Demo")


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


def _authenticate(username: str, password: str) -> dict | None:
    user = USERS.get(username)
    if user and bcrypt.checkpw(password.encode(), user["password_hash"]):
        return user
    return None


def _issue(username: str) -> str:
    payload = {
        "sub": username,
        "iat": datetime.now(timezone.utc),
        "exp": datetime.now(timezone.utc) + timedelta(minutes=TTL_MINUTES),
    }
    return jwt.encode(payload, SECRET, algorithm=ALGO)


# RFC 6750: 401 responses should state which auth scheme is expected.
_BEARER = {"WWW-Authenticate": "Bearer"}


def current_user(token: str = Depends(oauth2)) -> str:
    try:
        payload = jwt.decode(token, SECRET, algorithms=[ALGO])
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "token expired", headers=_BEARER
        ) from None
    except jwt.PyJWTError:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "invalid token", headers=_BEARER
        ) from None
    return payload["sub"]


@app.post("/token", response_model=Token)
def token(form: OAuth2PasswordRequestForm = Depends()):
    user = _authenticate(form.username, form.password)
    if not user:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "bad credentials", headers=_BEARER
        )
    return Token(access_token=_issue(user["username"]))


@app.get("/me")
def me(user: str = Depends(current_user)):
    return {"username": user}


@app.get("/public")
def public():
    return {"msg": "no auth needed"}
