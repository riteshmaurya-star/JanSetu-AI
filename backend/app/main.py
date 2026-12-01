from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

import app.models  # noqa: F401 - register all ORM models with Base.metadata
from app.api.v1 import admin, auth, complaints, health
from app.core.bootstrap import seed_database
from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.core.security import validate_csrf_token
from app.models.department import Department

_CSRF_EXEMPT_PATHS = {
    "/api/v1/auth/login",
    "/api/v1/auth/register",
    "/api/v1/auth/forgot-password",
}
_STATE_CHANGING_METHODS = {"POST", "PATCH", "PUT", "DELETE"}
_db_initialized = False


def _ensure_initialized() -> None:
    """Create tables and auto-seed demo data if empty (safe for serverless cold starts)."""
    global _db_initialized
    if _db_initialized:
        return
    Base.metadata.create_all(bind=engine)
    if settings.AUTO_SEED_ON_EMPTY:
        db = SessionLocal()
        try:
            if db.query(Department).count() == 0:
                seed_database(db, verbose=False)
        finally:
            db.close()
    _db_initialized = True


@asynccontextmanager
async def lifespan(app: FastAPI):
    _ensure_initialized()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-CSRF-Token", "Accept"],
    expose_headers=["X-CSRF-Token"],
)


@app.middleware("http")
async def csrf_protection_middleware(request: Request, call_next):
    """Ensure DB initialization on cold start and enforce CSRF on cookie-authenticated mutations."""
    _ensure_initialized()

    if (
        request.method in _STATE_CHANGING_METHODS
        and request.url.path.startswith("/api/")
        and request.url.path not in _CSRF_EXEMPT_PATHS
    ):
        has_session = "session" in request.cookies
        if has_session:
            header_token = request.headers.get("X-CSRF-Token")
            cookie_token = request.cookies.get("csrf_token")
            if not validate_csrf_token(header_token, cookie_token):
                return JSONResponse(
                    status_code=status.HTTP_403_FORBIDDEN,
                    content={"detail": "CSRF validation failed"},
                )

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    return response


@app.exception_handler(Exception)
async def safe_exception_handler(request: Request, exc: Exception):
    """Never expose raw stack traces or internal errors to clients."""
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An internal error occurred. Please try again later."},
    )


@app.get("/")
def root():
    """Root status endpoint."""
    return {
        "name": settings.APP_NAME,
        "status": "ok",
        "docs": "/docs",
        "health": "/api/v1/health",
    }


app.include_router(health.router)
app.include_router(auth.router)
app.include_router(complaints.router)
app.include_router(admin.router)
