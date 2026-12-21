from datetime import datetime, timedelta, timezone
from uuid import UUID

import jwt
from pwdlib import PasswordHash

from app.core.config import settings

password_hasher = PasswordHash.recommended()
ALGORITHM = "HS256"
ACCESS_TOKEN_MINUTES = 30


class InvalidTokenError(Exception):
    """Raised when a bearer token is invalid, expired, or misconfigured."""


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return password_hasher.verify(plain_password, password_hash)
    except (ValueError, TypeError):
        return False


def create_access_token(user_id: UUID) -> tuple[str, int]:
    secret = settings.jwt_secret_key
    if len(secret) < 32:
        raise RuntimeError("JWT_SECRET_KEY must contain at least 32 characters")

    expires_in = ACCESS_TOKEN_MINUTES * 60
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(seconds=expires_in),
        "type": "access",
    }
    token = jwt.encode(payload, secret, algorithm=ALGORITHM)
    return token, expires_in


def decode_access_token(token: str) -> UUID:
    secret = settings.jwt_secret_key
    if len(secret) < 32:
        raise InvalidTokenError("Authentication is not configured")
    try:
        payload = jwt.decode(token, secret, algorithms=[ALGORITHM], options={"require": ["sub", "exp"]})
        if payload.get("type") != "access":
            raise InvalidTokenError("Wrong token type")
        return UUID(payload["sub"])
    except (jwt.PyJWTError, KeyError, TypeError, ValueError) as exc:
        raise InvalidTokenError("Invalid access token") from exc
