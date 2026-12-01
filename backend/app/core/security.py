from __future__ import annotations

import secrets
from typing import Callable

from argon2 import PasswordHasher, Type
from argon2.exceptions import VerifyMismatchError, InvalidHashError, VerificationError
from fastapi import Depends, HTTPException, Request, status
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db

_ph = PasswordHasher(
    time_cost=3,
    memory_cost=65536,
    parallelism=4,
    hash_len=32,
    salt_len=16,
    type=Type.ID,
)

_serializer = URLSafeTimedSerializer(settings.SESSION_SECRET)

_SESSION_MAX_AGE = 86400  # 24 hours


# ---------------------------------------------------------------------------
# Password hashing
# ---------------------------------------------------------------------------

def hash_password(password: str) -> str:
    """Hash a plain-text password with Argon2id."""
    return _ph.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Return True if the plain password matches the hash, False otherwise."""
    try:
        return _ph.verify(hashed_password, plain_password)
    except (VerifyMismatchError, InvalidHashError, VerificationError):
        return False


# ---------------------------------------------------------------------------
# Session tokens
# ---------------------------------------------------------------------------

def create_session_token(user_id: str, role: str) -> str:
    """Create a signed session token containing user_id and role."""
    return _serializer.dumps({"user_id": user_id, "role": role})


def decode_session_token(token: str) -> dict | None:
    """Decode a session token. Returns the payload dict or None if invalid/expired."""
    try:
        data = _serializer.loads(token, max_age=_SESSION_MAX_AGE)
        if isinstance(data, dict) and "user_id" in data and "role" in data:
            return data
        return None
    except (BadSignature, SignatureExpired):
        return None


# ---------------------------------------------------------------------------
# CSRF
# ---------------------------------------------------------------------------

def generate_csrf_token() -> str:
    """Generate a cryptographically secure CSRF token."""
    return secrets.token_urlsafe(32)


def validate_csrf_token(request_token: str | None, cookie_token: str | None) -> bool:
    """Validate that the CSRF token header matches the cookie value."""
    if not request_token or not cookie_token:
        return False
    return secrets.compare_digest(request_token, cookie_token)


# ---------------------------------------------------------------------------
# Auth dependencies
# ---------------------------------------------------------------------------

def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
):
    """FastAPI dependency: extract and validate the session cookie, return the User ORM object."""
    from app.models.user import User  # local import to avoid circular deps

    session_token = request.cookies.get("session")
    if not session_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )

    payload = decode_session_token(session_token)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session",
        )

    user = db.query(User).filter(User.id == payload["user_id"], User.is_active.is_(True)).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )

    return user


def require_role(roles: list[str]) -> Callable:
    """Dependency factory: returns a dependency that checks the current user has one of the given roles."""
    def _role_checker(
        current_user=Depends(get_current_user),
    ):
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return current_user
    return _role_checker
