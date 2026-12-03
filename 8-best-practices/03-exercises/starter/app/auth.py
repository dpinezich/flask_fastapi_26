"""Task 3 — JWT auth (OAuth2 password flow).

TODO:
- authenticate(username, password) → dict|None: check the password with bcrypt.checkpw.
- issue_token(username, settings) → str: jwt.encode with sub, iat, exp (TTL from settings).
- current_user(token, settings) → str: jwt.decode, translate ExpiredSignatureError and
  PyJWTError into HTTPException(401), return payload['sub'].
  Always send 401 with headers={"WWW-Authenticate": "Bearer"} (RFC 6750).

The demo user is given — bcrypt creates a hash for 'wonderland' on import.
"""
from datetime import datetime, timedelta, timezone  # noqa: F401

import bcrypt
import jwt  # noqa: F401
from fastapi import Depends, HTTPException, status  # noqa: F401
from fastapi.security import OAuth2PasswordBearer

from .settings import Settings, get_settings  # noqa: F401

oauth2 = OAuth2PasswordBearer(tokenUrl="/token")

USERS: dict[str, dict] = {
    "alice": {
        "username": "alice",
        "password_hash": bcrypt.hashpw(b"wonderland", bcrypt.gensalt()),
    },
}


def authenticate(username: str, password: str) -> dict | None:
    # TODO: USERS lookup + bcrypt.checkpw(password.encode(), user["password_hash"])
    raise NotImplementedError("Task 3: implement authenticate")


def issue_token(username: str, settings) -> str:
    # TODO: jwt.encode with sub/iat/exp, HS256, settings.secret_key.get_secret_value()
    raise NotImplementedError("Task 3: implement issue_token")


def current_user(
    token: str = Depends(oauth2),
    settings=Depends(get_settings),
) -> str:
    # TODO: jwt.decode, translate errors into HTTPException(401)
    raise NotImplementedError("Task 3: implement current_user")
