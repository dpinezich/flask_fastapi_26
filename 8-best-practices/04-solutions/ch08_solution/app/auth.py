"""JWT auth for protected endpoints."""
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from .settings import Settings, get_settings

oauth2 = OAuth2PasswordBearer(tokenUrl="/token")

USERS: dict[str, dict] = {
    "alice": {
        "username": "alice",
        "password_hash": bcrypt.hashpw(b"wonderland", bcrypt.gensalt()),
    },
}


def authenticate(username: str, password: str) -> dict | None:
    user = USERS.get(username)
    if user and bcrypt.checkpw(password.encode(), user["password_hash"]):
        return user
    return None


def issue_token(username: str, settings: Settings) -> str:
    payload = {
        "sub": username,
        "iat": datetime.now(timezone.utc),
        "exp": datetime.now(timezone.utc)
        + timedelta(minutes=settings.jwt_ttl_minutes),
    }
    return jwt.encode(payload, settings.secret_key.get_secret_value(), algorithm="HS256")


def current_user(
    token: str = Depends(oauth2),
    settings: Settings = Depends(get_settings),
) -> str:
    try:
        payload = jwt.decode(
            token, settings.secret_key.get_secret_value(), algorithms=["HS256"]
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "token expired",
            headers={"WWW-Authenticate": "Bearer"},  # RFC 6750
        ) from None
    except jwt.PyJWTError:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "invalid token",
            headers={"WWW-Authenticate": "Bearer"},  # RFC 6750
        ) from None
    return payload["sub"]
