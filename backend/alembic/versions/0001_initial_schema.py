"""Create the initial security risk management schema.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-21
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def uuid_type() -> sa.types.TypeEngine:
    return sa.Uuid(as_uuid=True)


def enum_type(name: str, values: tuple[str, ...]) -> sa.Enum:
    return sa.Enum(*values, name=name, native_enum=False, create_constraint=True, length=32)


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", uuid_type(), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("full_name", sa.String(length=160), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", enum_type("user_role", ("admin", "project_manager", "security_analyst")), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "projects",
        sa.Column("id", uuid_type(), nullable=False),
        sa.Column("name", sa.String(length=180), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", enum_type("project_status", ("planning", "active", "on_hold", "completed", "archived")), server_default="planning", nullable=False),
        sa.Column("owner_id", uuid_type(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_projects_name", "projects", ["name"], unique=False)
    op.create_table(
        "project_members",
        sa.Column("project_id", uuid_type(), nullable=False),
        sa.Column("user_id", uuid_type(), nullable=False),
        sa.Column("role", enum_type("project_role", ("project_manager", "security_analyst")), nullable=False),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("project_id", "user_id"),
    )

    op.create_table(
        "tasks",
        sa.Column("id", uuid_type(), nullable=False),
        sa.Column("project_id", uuid_type(), nullable=False),
        sa.Column("title", sa.String(length=240), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", enum_type("task_status", ("todo", "in_progress", "blocked", "done")), server_default="todo", nullable=False),
        sa.Column("priority", enum_type("task_priority", ("low", "medium", "high", "critical")), server_default="medium", nullable=False),
        sa.Column("assignee_id", uuid_type(), nullable=True),
        sa.Column("created_by_id", uuid_type(), nullable=False),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["assignee_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_tasks_project_status", "tasks", ["project_id", "status"], unique=False)

    op.create_table(
        "security_risks",
        sa.Column("id", uuid_type(), nullable=False),
        sa.Column("project_id", uuid_type(), nullable=False),
        sa.Column("task_id", uuid_type(), nullable=True),
        sa.Column("title", sa.String(length=240), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("threat_category", sa.String(length=100), nullable=False),
        sa.Column("status", enum_type("risk_status", ("open", "under_review", "mitigating", "closed")), server_default="open", nullable=False),
        sa.Column("reported_by_id", uuid_type(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["reported_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["task_id"], ["tasks.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_security_risks_project_status", "security_risks", ["project_id", "status"], unique=False)

    op.create_table(
        "ai_analyses",
        sa.Column("id", uuid_type(), nullable=False),
        sa.Column("risk_id", uuid_type(), nullable=False),
        sa.Column("requested_by_id", uuid_type(), nullable=False),
        sa.Column("model_name", sa.String(length=120), nullable=False),
        sa.Column("status", enum_type("analysis_status", ("requested", "completed", "failed")), server_default="requested", nullable=False),
        sa.Column("context_snapshot", sa.JSON(), nullable=False),
        sa.Column("structured_response", sa.JSON(), nullable=True),
        sa.Column("error_summary", sa.Text(), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["requested_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["risk_id"], ["security_risks.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "risk_assessments",
        sa.Column("id", uuid_type(), nullable=False),
        sa.Column("risk_id", uuid_type(), nullable=False),
        sa.Column("likelihood", sa.Integer(), nullable=False),
        sa.Column("impact", sa.Integer(), nullable=False),
        sa.Column("risk_score", sa.Integer(), nullable=False),
        sa.Column("classification", enum_type("risk_classification", ("low", "medium", "high", "critical")), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.Column("assessed_by_id", uuid_type(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("likelihood BETWEEN 1 AND 5", name="ck_assessment_likelihood_1_5"),
        sa.CheckConstraint("impact BETWEEN 1 AND 5", name="ck_assessment_impact_1_5"),
        sa.CheckConstraint("risk_score = likelihood * impact", name="ck_assessment_score_formula"),
        sa.CheckConstraint("(risk_score BETWEEN 1 AND 4 AND classification = 'low') OR (risk_score BETWEEN 5 AND 9 AND classification = 'medium') OR (risk_score BETWEEN 10 AND 16 AND classification = 'high') OR (risk_score BETWEEN 17 AND 25 AND classification = 'critical')", name="ck_assessment_classification_matches_score"),
        sa.ForeignKeyConstraint(["assessed_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["risk_id"], ["security_risks.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "mitigation_actions",
        sa.Column("id", uuid_type(), nullable=False),
        sa.Column("risk_id", uuid_type(), nullable=False),
        sa.Column("title", sa.String(length=240), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("status", enum_type("mitigation_status", ("proposed", "approved", "in_progress", "completed", "rejected", "cancelled")), server_default="proposed", nullable=False),
        sa.Column("assigned_to_id", uuid_type(), nullable=True),
        sa.Column("created_by_id", uuid_type(), nullable=False),
        sa.Column("approved_by_id", uuid_type(), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status NOT IN ('approved', 'in_progress', 'completed') OR (approved_by_id IS NOT NULL AND approved_at IS NOT NULL)", name="ck_mitigation_active_requires_human_approval"),
        sa.ForeignKeyConstraint(["approved_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["assigned_to_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["risk_id"], ["security_risks.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", uuid_type(), nullable=False),
        sa.Column("actor_id", uuid_type(), nullable=True),
        sa.Column("action", sa.String(length=120), nullable=False),
        sa.Column("entity_type", sa.String(length=80), nullable=False),
        sa.Column("entity_id", uuid_type(), nullable=True),
        sa.Column("details", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_audit_logs_entity", "audit_logs", ["entity_type", "entity_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_audit_logs_entity", table_name="audit_logs")
    op.drop_table("audit_logs")
    op.drop_table("mitigation_actions")
    op.drop_table("risk_assessments")
    op.drop_table("ai_analyses")
    op.drop_index("ix_security_risks_project_status", table_name="security_risks")
    op.drop_table("security_risks")
    op.drop_index("ix_tasks_project_status", table_name="tasks")
    op.drop_table("tasks")
    op.drop_table("project_members")
    op.drop_index("ix_projects_name", table_name="projects")
    op.drop_table("projects")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
