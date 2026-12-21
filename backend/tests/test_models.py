from sqlalchemy import create_engine, inspect

import app.models
from app.db.base import Base
from app.models import MitigationAction, MitigationStatus, RiskAssessment, RiskClassification


def test_all_required_tables_create_on_sqlite() -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)

    assert set(inspect(engine).get_table_names()) == {
        "users",
        "projects",
        "project_members",
        "tasks",
        "security_risks",
        "ai_analyses",
        "risk_assessments",
        "mitigation_actions",
        "audit_logs",
    }


def test_risk_assessment_database_constraints_are_defined() -> None:
    constraints = {item.name for item in RiskAssessment.__table__.constraints}

    assert "ck_assessment_likelihood_1_5" in constraints
    assert "ck_assessment_impact_1_5" in constraints
    assert "ck_assessment_score_formula" in constraints
    assert "ck_assessment_classification_matches_score" in constraints


def test_mitigation_requires_recorded_human_approval_before_execution() -> None:
    constraint = next(
        item
        for item in MitigationAction.__table__.constraints
        if item.name == "ck_mitigation_active_requires_human_approval"
    )

    assert "approved_by_id IS NOT NULL" in str(constraint.sqltext)
    assert "approved_at IS NOT NULL" in str(constraint.sqltext)
    assert MitigationStatus.PROPOSED.value == "proposed"
    assert RiskClassification.CRITICAL.value == "critical"
