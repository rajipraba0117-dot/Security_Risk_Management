from collections.abc import Generator
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models import Project, RiskAssessment, SecurityRisk, User, UserRole
from app.schemas.risk_analysis import RiskAnalysisProposal
from app.services.security import hash_password

TEST_JWT_SECRET = "risk-import-tests-signing-secret-with-32-characters"
TEST_PASSWORD = "excel-import-test-password"


@pytest.fixture
def api_setup(
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[tuple[TestClient, Session, User, Project], None, None]:
    monkeypatch.setattr(settings, "jwt_secret_key", TEST_JWT_SECRET)
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    db = sessions()
    user = User(
        email="analyst@example.com",
        full_name="Test Analyst",
        password_hash=hash_password(TEST_PASSWORD),
        role=UserRole.SECURITY_ANALYST,
    )
    db.add(user)
    db.flush()
    project = Project(name="Customer Portal", owner_id=user.id)
    db.add(project)
    db.commit()
    db.refresh(user)
    db.refresh(project)

    def override_db() -> Generator[Session, None, None]:
        yield db

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as client:
        yield client, db, user, project
    app.dependency_overrides.clear()
    db.close()
    Base.metadata.drop_all(engine)
    engine.dispose()


def workbook_bytes(project_name: str = "Customer Portal") -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["serial_number", "project", "description"])
    sheet.append(["INC-42", project_name, "Customer records are exposed through an overly broad account export."])
    output = BytesIO()
    workbook.save(output)
    workbook.close()
    return output.getvalue()


def login(client: TestClient) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "analyst@example.com", "password": TEST_PASSWORD},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def proposal() -> RiskAnalysisProposal:
    return RiskAnalysisProposal(
        potential_incident="Unauthorized customer record disclosure",
        threat_category="Data exposure",
        likelihood=3,
        impact=4,
        rationale="Broad export access could expose customer records; confirm current authorization controls and access logs.",
        mitigation_recommendations=["Review export permissions and enforce least privilege."],
    )


def test_template_requires_auth_and_downloads_xlsx(api_setup: tuple[TestClient, Session, User, Project]) -> None:
    client, _, _, _ = api_setup
    unauthorized = client.get("/api/v1/security-risks/excel-template")
    assert unauthorized.status_code == 401

    response = client.get(
        "/api/v1/security-risks/excel-template", headers=login(client)
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith(
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    workbook = Workbook()
    workbook.close()
    assert len(response.content) > 100


def test_analyze_upload_calculates_backend_score_and_persists_nothing(
    api_setup: tuple[TestClient, Session, User, Project], monkeypatch: pytest.MonkeyPatch
) -> None:
    client, db, _, _ = api_setup
    monkeypatch.setattr("app.api.risk_import.analyze_risk_row", lambda **_kwargs: proposal())

    response = client.post(
        "/api/v1/security-risks/analyze-excel",
        headers=login(client),
        files={"file": ("risks.xlsx", workbook_bytes(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["review_required"] is True
    assert body["analyzed_rows"] == 1
    assert body["results"][0]["serial_number"] == "INC-42"
    assert body["results"][0]["risk_score"] == 12
    assert body["results"][0]["classification"] == "high"
    assert body["results"][0]["status"] == "under_review"
    assert db.scalar(select(func.count()).select_from(SecurityRisk)) == 0
    assert db.scalar(select(func.count()).select_from(RiskAssessment)) == 0


def test_upload_accepts_a_project_name_not_yet_in_the_workspace(
    api_setup: tuple[TestClient, Session, User, Project], monkeypatch: pytest.MonkeyPatch
) -> None:
    client, _, _, _ = api_setup
    analyzed_context: list[str] = []

    def mocked_analysis(**kwargs: str) -> RiskAnalysisProposal:
        analyzed_context.append(kwargs["project_name"])
        return proposal()

    monkeypatch.setattr("app.api.risk_import.analyze_risk_row", mocked_analysis)
    headers = login(client)

    bad_file = client.post(
        "/api/v1/security-risks/analyze-excel",
        headers=headers,
        files={"file": ("risks.csv", b"not excel", "text/csv")},
    )
    new_project = client.post(
        "/api/v1/security-risks/analyze-excel",
        headers=headers,
        files={"file": ("risks.xlsx", workbook_bytes("Orion"), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )

    assert bad_file.status_code == 415
    assert new_project.status_code == 200
    assert new_project.json()["results"][0]["project_name"] == "Orion"
    assert analyzed_context == ["Orion"]


def test_ai_not_configured_returns_clear_error_without_writing_risks(
    api_setup: tuple[TestClient, Session, User, Project], monkeypatch: pytest.MonkeyPatch
) -> None:
    client, db, _, _ = api_setup
    from app.services.ai_risk_analyzer import AIAnalysisUnavailable

    def unavailable(**_kwargs: object) -> RiskAnalysisProposal:
        raise AIAnalysisUnavailable("AI analysis is not configured.")

    monkeypatch.setattr("app.api.risk_import.analyze_risk_row", unavailable)
    response = client.post(
        "/api/v1/security-risks/analyze-excel",
        headers=login(client),
        files={"file": ("risks.xlsx", workbook_bytes(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )

    assert response.status_code == 503
    assert db.scalar(select(func.count()).select_from(SecurityRisk)) == 0
