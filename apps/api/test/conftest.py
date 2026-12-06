"""Pytest fixtures — in-memory SQLite, API client, auth helpers.

Environment is configured BEFORE any ``app`` import so settings pick up
test values. The rate limiter and Celery enqueue are stubbed so tests are
deterministic and never touch Redis.
"""

import os

# --- Test environment (must precede app imports) ---------------------------
os.environ["DATABASE_URL"] = "sqlite://"  # unused directly; tests build their own engine
os.environ["SECRET_KEY"] = "test-secret-key-for-ci-only-needs-at-least-32-bytes-of-entropy"
os.environ["RATE_LIMIT_REQUESTS"] = "10000"
os.environ["SEED_ON_START"] = "false"
os.environ["AUTO_CREATE_TABLES"] = "false"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401  — register all models on Base.metadata
import app.workers as workers_pkg
import app.core.rate_limiter as rate_limiter_module
from app.core.security import hash_password
from app.database.base import Base
from app.database.session import get_db
from app.main import create_app
from app.repositories.user_repository import user_repository

ADMIN_EMAIL = "admin@test.thunderflow"
ADMIN_PASSWORD = "AdminPassw0rd"


class _AllowAllLimiter:
    """Never trips — rate limiting is covered separately by unit tests."""

    def check(self, key: str, limit: int, window_seconds: int) -> tuple[bool, int]:
        return True, limit


class _NoBroker:
    """Never queues — background tasks are exercised via workflow tests."""

    def __call__(self, task_name: str, **kwargs) -> bool:
        return False


rate_limiter_module.limiter = _AllowAllLimiter()
workers_pkg.enqueue = _NoBroker()


@pytest.fixture()
def db_session():
    """Fresh in-memory database per test (StaticPool shares one connection)."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)
    session = factory()
    yield session
    session.close()
    engine.dispose()


@pytest.fixture()
def client(db_session):
    application = create_app()
    application.dependency_overrides[get_db] = lambda: db_session
    return TestClient(application)


@pytest.fixture()
def admin(db_session):
    """Admin created directly in the database (bypasses the API bootstrap)."""
    return user_repository.create(
        db_session,
        {
            "email": ADMIN_EMAIL,
            "hashed_password": hash_password(ADMIN_PASSWORD),
            "full_name": "Ada Storm",
            "role": "admin",
        },
    )


@pytest.fixture()
def manager(db_session):
    return user_repository.create(
        db_session,
        {
            "email": "manager@test.thunderflow",
            "hashed_password": hash_password("ManagerPass0rd"),
            "full_name": "Reed Volt",
            "role": "manager",
        },
    )


def _login_headers(client: TestClient, email: str, password: str) -> dict:
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture()
def admin_headers(client, admin):
    return _login_headers(client, ADMIN_EMAIL, ADMIN_PASSWORD)


@pytest.fixture()
def manager_headers(client, manager):
    return _login_headers(client, manager.email, "ManagerPass0rd")


@pytest.fixture()
def member_headers(client):
    """A member registered through the public API."""
    registration = client.post(
        "/api/v1/auth/register",
        json={"email": "member@test.thunderflow", "password": "MemberPass1", "full_name": "Iris Bolt"},
    )
    assert registration.status_code == 201, registration.text
    return _login_headers(client, "member@test.thunderflow", "MemberPass1")


@pytest.fixture()
def demo_project(client, admin_headers):
    """An active-in-progress draft project owned by the admin, with one teammate member."""
    teammate = client.post(
        "/api/v1/auth/register",
        json={"email": "teammate@test.thunderflow", "password": "Teammate1Pass", "full_name": "Sam Cloud"},
    )
    assert teammate.status_code == 201, teammate.text
    created = client.post(
        "/api/v1/projects",
        json={"name": "Customer Portal Revamp", "description": "Portal redesign", "budget": 50000},
        headers=admin_headers,
    )
    assert created.status_code == 201, created.text
    project = created.json()
    client.post(
        f"/api/v1/projects/{project['id']}/members",
        json={"user_id": teammate.json()["id"], "role": "contributor"},
        headers=admin_headers,
    )
    return project
