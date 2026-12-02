"""Password hashing (PBKDF2) and JWT issuing/verification.

Passwords use ``hashlib.pbkdf2_hmac`` with a per-password random salt — no
external C dependency, FIPS-friendly, and constant-time verification via
``hmac.compare_digest``. Tokens are HS256 JWTs issued with PyJWT.
"""

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt

from app.core.config import settings
from app.core.exceptions import AuthenticationError

PBKDF2_SCHEME = "pbkdf2_sha256"


# --- Passwords -------------------------------------------------------------


def hash_password(password: str) -> str:
    """Hash a password, returning ``scheme$rounds$salt$digest``."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), settings.PASSWORD_ITERATIONS
    )
    return f"{PBKDF2_SCHEME}${settings.PASSWORD_ITERATIONS}${salt}${digest.hex()}"


def verify_password(password: str, hashed: str) -> bool:
    """Constant-time password verification against a stored hash."""
    try:
        scheme, rounds, salt, digest = hashed.split("$")
        if scheme != PBKDF2_SCHEME:
            return False
    except ValueError:
        return False
    candidate = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), int(rounds)
    )
    return hmac.compare_digest(candidate.hex(), digest)


# --- JWTs -------------------------------------------------------------------


def _create_token(
    subject: str,
    token_type: str,
    expires_delta: timedelta,
    extra_claims: dict[str, Any] | None = None,
) -> tuple[str, str]:
    """Build a signed JWT; returns ``(token, jti)``."""
    jti = secrets.token_urlsafe(16)
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": subject,
        "type": token_type,
        "iat": now,
        "exp": now + expires_delta,
        "jti": jti,
    }
    if extra_claims:
        payload.update(extra_claims)
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, jti


def create_access_token(user_id: int, role: str) -> str:
    """Short-lived access token carrying the user id and role."""
    token, _ = _create_token(
        str(user_id),
        "access",
        timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        {"role": role, "scope": "thunderflow"},
    )
    return token


def create_refresh_token(user_id: int) -> tuple[str, str]:
    """Long-lived refresh token; returns ``(token, jti)`` for session tracking."""
    return _create_token(str(user_id), "refresh", timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS))


def decode_token(token: str, expected_type: str = "access") -> dict[str, Any]:
    """Decode and validate a JWT, raising ``AuthenticationError`` on failure."""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except jwt.ExpiredSignatureError as exc:
        raise AuthenticationError("Token has expired") from exc
    except jwt.InvalidTokenError as exc:
        raise AuthenticationError("Invalid token") from exc

    if payload.get("type") != expected_type:
        raise AuthenticationError("Invalid token type")
    if "sub" not in payload:
        raise AuthenticationError("Invalid token payload")
    return payload


# --- Opaque token helpers -----------------------------------------------------


def hash_token(token: str) -> str:
    """SHA-256 fingerprint used to store refresh tokens server-side."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
