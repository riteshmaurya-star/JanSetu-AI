from __future__ import annotations

import sys
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import app.models  # noqa: F401
from app.core.database import Base, get_db
from app.core.security import hash_password
from app.main import app
from app.middleware.rate_limit import _login_limiter, _register_limiter
from app.models.department import Department
from app.models.officer_profile import OfficerProfile
from app.models.user import User


@pytest.fixture()
def db_session_factory():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(
        bind=engine,
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
    )

    # Seed departments, admin, and two officers for tests
    db = TestingSessionLocal()
    try:
        roads = Department(
            id=str(uuid.uuid4()),
            name="Roads & Transport",
            description="Roads department",
        )
        water = Department(
            id=str(uuid.uuid4()),
            name="Water Supply",
            description="Water department",
        )
        db.add_all([roads, water])
        db.flush()

        admin = User(
            id=str(uuid.uuid4()),
            email="admin@jansetu.ai",
            display_name="Admin User",
            password_hash=hash_password("Admin@123456"),
            role="admin",
            is_active=True,
        )
        officer_roads = User(
            id=str(uuid.uuid4()),
            email="officer@jansetu.ai",
            display_name="Roads Officer",
            password_hash=hash_password("Officer@123456"),
            role="officer",
            is_active=True,
        )
        officer_water = User(
            id=str(uuid.uuid4()),
            email="water_officer@jansetu.ai",
            display_name="Water Officer",
            password_hash=hash_password("Officer@123456"),
            role="officer",
            is_active=True,
        )
        db.add_all([admin, officer_roads, officer_water])
        db.flush()

        db.add_all([
            OfficerProfile(
                id=str(uuid.uuid4()),
                user_id=officer_roads.id,
                department_id=roads.id,
                designation="Senior Officer",
            ),
            OfficerProfile(
                id=str(uuid.uuid4()),
                user_id=officer_water.id,
                department_id=water.id,
                designation="Water Officer",
            ),
        ])
        db.commit()
    finally:
        db.close()

    yield TestingSessionLocal
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session_factory, tmp_path, monkeypatch):
    # Clear rate limiters between tests
    _login_limiter._store.clear()
    _register_limiter._store.clear()

    # Isolate file uploads to pytest tmp_path and skip touching disk DB
    from app.core import config
    import app.main as main_mod
    monkeypatch.setattr(config.settings, "UPLOAD_DIR", str(tmp_path / "private_uploads"))
    monkeypatch.setattr(main_mod, "_db_initialized", True)

    def override_get_db():
        db = db_session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def register_citizen(client: TestClient, email: str, display_name: str, password: str = "Citizen@123"):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "display_name": display_name, "password": password},
    )
    assert res.status_code == 201, res.text
    return res.json()


def login_user(client: TestClient, email: str, password: str):
    res = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert res.status_code == 200, res.text
    return res.json()


def csrf_headers(client: TestClient) -> dict[str, str]:
    token = client.cookies.get("csrf_token")
    if not token:
        res = client.get("/api/v1/auth/csrf-token")
        token = res.json()["csrf_token"]
    return {"X-CSRF-Token": token}
