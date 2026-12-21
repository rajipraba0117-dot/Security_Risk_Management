from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.dependencies import get_current_user
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models import User, UserRole
from app.services.security import hash_password

TEST_JWT_SECRET = "test-only-signing-secret-with-at-least-32-characters"


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    test_sessions = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with test_sessions() as session:
        yield session
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def auth_client(
    monkeypatch: pytest.MonkeyPatch,
    db_session: Session,
) -> Generator[TestClient, None, None]:
    from app.core.config import settings

    monkeypatch.setattr(settings, "jwt_secret_key", TEST_JWT_SECRET)

    def override_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def test_login_and_current_user(auth_client: TestClient, db_session: Session) -> None:
    admin = User(
        email="admin@example.test",
        full_name="Test Admin",
        password_hash=hash_password("correct-horse-battery-42"),
        role=UserRole.ADMIN,
    )
    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)

    response = auth_client.post(
        "/api/v1/auth/login",
        json={"email": admin.email, "password": "correct-horse-battery-42"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["token_type"] == "bearer"
    assert payload["user"]["role"] == "admin"
    assert "password_hash" not in payload["user"]

    me = auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {payload['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["id"] == str(admin.id)


def test_login_rejects_bad_password_and_unknown_email(
    auth_client: TestClient, db_session: Session
) -> None:
    admin = User(
        email="admin@example.test",
        full_name="Test Admin",
        password_hash=hash_password("correct-horse-battery-42"),
        role=UserRole.ADMIN,
    )
    db_session.add(admin)
    db_session.commit()

    wrong_password = auth_client.post(
        "/api/v1/auth/login",
        json={"email": admin.email, "password": "wrong-password"},
    )
    unknown_user = auth_client.post(
        "/api/v1/auth/login",
        json={"email": "missing@example.test", "password": "wrong-password"},
    )

    assert wrong_password.status_code == 401
    assert unknown_user.status_code == 401
    assert wrong_password.json() == unknown_user.json()


def test_inactive_user_cannot_login(auth_client: TestClient, db_session: Session) -> None:
    user = User(
        email="inactive@example.test",
        full_name="Inactive User",
        password_hash=hash_password("correct-horse-battery-42"),
        role=UserRole.SECURITY_ANALYST,
        is_active=False,
    )
    db_session.add(user)
    db_session.commit()

    response = auth_client.post(
        "/api/v1/auth/login",
        json={"email": user.email, "password": "correct-horse-battery-42"},
    )
    assert response.status_code == 401


def test_user_management_is_admin_only(auth_client: TestClient, db_session: Session) -> None:
    analyst = User(
        email="analyst@example.test",
        full_name="Test Analyst",
        password_hash=hash_password("correct-horse-battery-42"),
        role=UserRole.SECURITY_ANALYST,
    )
    db_session.add(analyst)
    db_session.commit()

    token = auth_client.post(
        "/api/v1/auth/login",
        json={"email": analyst.email, "password": "correct-horse-battery-42"},
    ).json()["access_token"]
    response = auth_client.get(
        "/api/v1/users", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 403


def test_admin_can_create_users_without_exposing_password_hash(
    auth_client: TestClient, db_session: Session
) -> None:
    admin = User(
        email="admin@example.test",
        full_name="Test Admin",
        password_hash=hash_password("correct-horse-battery-42"),
        role=UserRole.ADMIN,
    )
    db_session.add(admin)
    db_session.commit()

    token = auth_client.post(
        "/api/v1/auth/login",
        json={"email": admin.email, "password": "correct-horse-battery-42"},
    ).json()["access_token"]
    response = auth_client.post(
        "/api/v1/users",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "email": "manager@example.test",
            "full_name": "Project Manager",
            "password": "a-very-long-safe-password",
            "role": "project_manager",
        },
    )

    assert response.status_code == 201
    assert response.json()["role"] == "project_manager"
    assert "password_hash" not in response.json()


def test_last_admin_cannot_be_deactivated(auth_client: TestClient, db_session: Session) -> None:
    admin = User(
        email="admin@example.test",
        full_name="Test Admin",
        password_hash=hash_password("correct-horse-battery-42"),
        role=UserRole.ADMIN,
    )
    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)
    admin_id = str(admin.id)

    token = auth_client.post(
        "/api/v1/auth/login",
        json={"email": admin.email, "password": "correct-horse-battery-42"},
    ).json()["access_token"]
    response = auth_client.patch(
        f"/api/v1/users/{admin_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"is_active": False},
    )
    assert response.status_code == 400
