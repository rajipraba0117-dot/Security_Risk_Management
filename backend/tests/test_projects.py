from collections.abc import Generator
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models import AuditLog, Project, ProjectMember, ProjectRole, User, UserRole
from app.services.security import hash_password

TEST_JWT_SECRET = "project-tests-signing-secret-with-32-characters-minimum"
TEST_PASSWORD = "project-test-password-2026"


@pytest.fixture
def project_client(
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[tuple[TestClient, Session], None, None]:
    monkeypatch.setattr(settings, "jwt_secret_key", TEST_JWT_SECRET)
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    test_sessions = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    db = test_sessions()

    def override_db() -> Generator[Session, None, None]:
        yield db

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as client:
        yield client, db
    app.dependency_overrides.clear()
    db.close()
    Base.metadata.drop_all(engine)
    engine.dispose()


def add_user(db: Session, email: str, role: UserRole) -> User:
    user = User(
        email=email,
        full_name=email.split("@", 1)[0].title(),
        password_hash=hash_password(TEST_PASSWORD),
        role=role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def auth_headers(client: TestClient, email: str) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": TEST_PASSWORD},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def create_project(client: TestClient, headers: dict[str, str], name: str = "Example Project") -> dict:
    response = client.post(
        "/api/v1/projects",
        headers=headers,
        json={"name": name, "description": "Project for API tests"},
    )
    assert response.status_code == 201
    return response.json()


def test_project_manager_creates_owned_project_and_is_added_as_manager(
    project_client: tuple[TestClient, Session],
) -> None:
    client, db = project_client
    manager = add_user(db, "manager@example.com", UserRole.PROJECT_MANAGER)
    headers = auth_headers(client, manager.email)

    response = client.post(
        "/api/v1/projects",
        headers=headers,
        json={"name": "  Secure Portal  ", "description": "Risk review"},
    )

    assert response.status_code == 201
    project = response.json()
    assert project["name"] == "Secure Portal"
    assert project["status"] == "planning"
    assert project["owner_id"] == str(manager.id)
    membership = db.get(ProjectMember, (UUID(project["id"]), manager.id))
    assert membership is not None
    assert membership.role is ProjectRole.PROJECT_MANAGER


def test_security_analyst_cannot_create_project(
    project_client: tuple[TestClient, Session],
) -> None:
    client, db = project_client
    analyst = add_user(db, "analyst@example.com", UserRole.SECURITY_ANALYST)

    response = client.post(
        "/api/v1/projects",
        headers=auth_headers(client, analyst.email),
        json={"name": "Not Allowed"},
    )

    assert response.status_code == 403


def test_project_list_is_scoped_to_user_membership(
    project_client: tuple[TestClient, Session],
) -> None:
    client, db = project_client
    first_manager = add_user(db, "first@example.com", UserRole.PROJECT_MANAGER)
    second_manager = add_user(db, "second@example.com", UserRole.PROJECT_MANAGER)
    first_headers = auth_headers(client, first_manager.email)
    second_headers = auth_headers(client, second_manager.email)
    first = create_project(client, first_headers, "First Project")
    create_project(client, second_headers, "Second Project")

    response = client.get("/api/v1/projects", headers=first_headers)

    assert response.status_code == 200
    assert [project["id"] for project in response.json()] == [first["id"]]


def test_member_can_read_project_but_cannot_manage_it(
    project_client: tuple[TestClient, Session],
) -> None:
    client, db = project_client
    manager = add_user(db, "manager@example.com", UserRole.PROJECT_MANAGER)
    analyst = add_user(db, "member@example.com", UserRole.SECURITY_ANALYST)
    manager_headers = auth_headers(client, manager.email)
    analyst_headers = auth_headers(client, analyst.email)
    project = create_project(client, manager_headers)
    db.add(ProjectMember(
        project_id=UUID(project["id"]), user_id=analyst.id, role=ProjectRole.SECURITY_ANALYST
    ))
    db.commit()

    read_response = client.get(f"/api/v1/projects/{project['id']}", headers=analyst_headers)
    update_response = client.patch(
        f"/api/v1/projects/{project['id']}",
        headers=analyst_headers,
        json={"status": "active"},
    )

    assert read_response.status_code == 200
    assert update_response.status_code == 403


def test_project_manager_adds_member_and_duplicate_is_rejected(
    project_client: tuple[TestClient, Session],
) -> None:
    client, db = project_client
    manager = add_user(db, "manager@example.com", UserRole.PROJECT_MANAGER)
    analyst = add_user(db, "analyst@example.com", UserRole.SECURITY_ANALYST)
    manager_headers = auth_headers(client, manager.email)
    project = create_project(client, manager_headers)
    payload = {"user_id": str(analyst.id), "role": "security_analyst"}

    added = client.post(
        f"/api/v1/projects/{project['id']}/members", headers=manager_headers, json=payload
    )
    duplicate = client.post(
        f"/api/v1/projects/{project['id']}/members", headers=manager_headers, json=payload
    )
    listed = client.get(f"/api/v1/projects/{project['id']}/members", headers=manager_headers)

    assert added.status_code == 201
    assert added.json()["user"]["email"] == analyst.email
    assert duplicate.status_code == 409
    assert len(listed.json()) == 2
    assert db.scalar(select(AuditLog).where(AuditLog.action == "project.member_added")) is not None


def test_non_member_cannot_discover_project_and_last_project_owner_cannot_delete(
    project_client: tuple[TestClient, Session],
) -> None:
    client, db = project_client
    owner = add_user(db, "owner@example.com", UserRole.PROJECT_MANAGER)
    outsider = add_user(db, "outsider@example.com", UserRole.SECURITY_ANALYST)
    owner_headers = auth_headers(client, owner.email)
    outsider_headers = auth_headers(client, outsider.email)
    project = create_project(client, owner_headers)

    hidden = client.get(f"/api/v1/projects/{project['id']}", headers=outsider_headers)
    deleted = client.delete(
        f"/api/v1/projects/{project['id']}/members/{owner.id}", headers=owner_headers
    )

    assert hidden.status_code == 404
    assert deleted.status_code == 400
    assert db.get(Project, UUID(project["id"])) is not None
