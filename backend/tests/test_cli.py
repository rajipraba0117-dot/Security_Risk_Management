from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.models import AuditLog, User, UserRole
from app.services.security import hash_password, verify_password
from app.cli import reset_user_password


def test_local_cli_password_reset_updates_hash_and_audits() -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        user = User(
            email="admin@example.com",
            full_name="Test Admin",
            password_hash=hash_password("old-password-value-123"),
            role=UserRole.ADMIN,
        )
        db.add(user)
        db.commit()
        original_hash = user.password_hash

        assert reset_user_password(db, " ADMIN@example.com ", "new-password-value-456") is True
        db.refresh(user)
        log = db.scalar(select(AuditLog).where(AuditLog.action == "user.password_reset_cli"))

        assert user.password_hash != original_hash
        assert verify_password("new-password-value-456", user.password_hash)
        assert not verify_password("old-password-value-123", user.password_hash)
        assert log is not None
        assert log.actor_id is None
        assert log.entity_id == user.id

        assert reset_user_password(db, "missing@example.com", "new-password-value-456") is False
    Base.metadata.drop_all(engine)
    engine.dispose()
