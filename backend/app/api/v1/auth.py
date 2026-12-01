from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import (
    create_session_token,
    generate_csrf_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.middleware.rate_limit import _get_client_ip, rate_limit_login, rate_limit_register
from app.models.user import User
from app.schemas.auth import CSRFTokenResponse, LoginRequest, RegisterRequest, UserResponse
from app.services.audit_service import log_audit

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


def _cookie_policy() -> tuple[bool, str]:
    is_secure = settings.is_production or settings.CROSS_SITE_COOKIES
    samesite = "none" if settings.CROSS_SITE_COOKIES else "lax"
    return is_secure, samesite


def _set_auth_cookies(response: Response, user: User) -> str:
    """Attach HttpOnly session cookie and readable CSRF cookie."""
    is_secure, samesite = _cookie_policy()
    session_token = create_session_token(user.id, user.role)
    csrf_token = generate_csrf_token()

    response.set_cookie(
        key="session",
        value=session_token,
        httponly=True,
        samesite=samesite,
        secure=is_secure,
        path="/",
        max_age=86400,
    )
    response.set_cookie(
        key="csrf_token",
        value=csrf_token,
        httponly=False,
        samesite=samesite,
        secure=is_secure,
        path="/",
        max_age=86400,
    )
    response.headers["X-CSRF-Token"] = csrf_token
    return csrf_token


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    _: None = Depends(rate_limit_register),
):
    """Public citizen registration. Role is always hardcoded to 'citizen'."""
    email_norm = payload.email.strip().lower()
    existing = db.query(User).filter(User.email == email_norm).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        id=str(uuid.uuid4()),
        email=email_norm,
        display_name=payload.display_name.strip(),
        password_hash=hash_password(payload.password),
        role="citizen",  # Mandatory: public registration NEVER allows role selection
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    _set_auth_cookies(response, user)
    log_audit(
        db=db,
        actor_id=user.id,
        action="user_registered",
        resource_type="user",
        resource_id=user.id,
        details={"role": "citizen"},
        ip_address=_get_client_ip(request),
    )
    return user


@router.post("/login", response_model=UserResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    _: None = Depends(rate_limit_login),
):
    """Authenticate with email and password. Sets HttpOnly session cookie."""
    email_norm = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email_norm).first()

    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    _set_auth_cookies(response, user)
    log_audit(
        db=db,
        actor_id=user.id,
        action="user_logged_in",
        resource_type="user",
        resource_id=user.id,
        details={"role": user.role},
        ip_address=_get_client_ip(request),
    )
    return user


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Clear auth cookies and log out current user."""
    response.delete_cookie(key="session", path="/")
    response.delete_cookie(key="csrf_token", path="/")
    log_audit(
        db=db,
        actor_id=current_user.id,
        action="user_logged_out",
        resource_type="user",
        resource_id=current_user.id,
        ip_address=_get_client_ip(request),
    )
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    """Return currently authenticated user profile."""
    return current_user


@router.get("/csrf-token", response_model=CSRFTokenResponse)
def get_csrf_token(response: Response):
    """Generate and set a fresh CSRF token cookie."""
    is_secure, samesite = _cookie_policy()
    token = generate_csrf_token()
    response.set_cookie(
        key="csrf_token",
        value=token,
        httponly=False,
        samesite=samesite,
        secure=is_secure,
        path="/",
        max_age=86400,
    )
    response.headers["X-CSRF-Token"] = token
    return CSRFTokenResponse(csrf_token=token)


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest):
    """Generic password reset acknowledgment without account enumeration."""
    return {
        "message": (
            "If an account with that email exists, password reset instructions "
            "have been queued. Contact your administrator for local demo resets."
        )
    }
