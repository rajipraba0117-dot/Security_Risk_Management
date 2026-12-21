import argparse
import getpass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal, get_engine
from app.models import AuditLog, User, UserRole
from app.services.security import hash_password


def create_initial_admin() -> None:
    with SessionLocal(bind=get_engine()) as db:
        user_count = db.scalar(select(func.count()).select_from(User)) or 0
        if user_count:
            raise SystemExit("Initial admin setup is only allowed when the users table is empty.")

        email = input("Admin email: ").strip().lower()
        full_name = input("Admin full name: ").strip()
        password = getpass.getpass("Admin password (12+ characters): ")
        confirmation = getpass.getpass("Confirm password: ")
        if password != confirmation:
            raise SystemExit("Passwords did not match; no account was created.")
        if len(password) < 12 or len(password) > 128:
            raise SystemExit("Password must be between 12 and 128 characters.")
        if not email or "@" not in email or not full_name:
            raise SystemExit("Provide a valid email address and a non-empty name.")

        db.add(User(
            email=email,
            full_name=full_name,
            password_hash=hash_password(password),
            role=UserRole.ADMIN,
        ))
        db.commit()
        print("Initial admin account created. Sign in through POST /api/v1/auth/login.")


def reset_user_password(db: Session, email: str, password: str) -> bool:
    """Change a user's password from the trusted local administration CLI."""
    normalized_email = email.strip().lower()
    user = db.scalar(select(User).where(User.email == normalized_email))
    if user is None:
        return False

    user.password_hash = hash_password(password)
    db.add(
        AuditLog(
            actor_id=None,
            action="user.password_reset_cli",
            entity_type="user",
            entity_id=user.id,
            details={"method": "local_cli"},
        )
    )
    db.commit()
    return True


def reset_password() -> None:
    email = input("Account email to reset: ").strip().lower()
    password = getpass.getpass("New password (12+ characters): ")
    confirmation = getpass.getpass("Confirm new password: ")
    if password != confirmation:
        raise SystemExit("Passwords did not match; no change was made.")
    if len(password) < 12 or len(password) > 128:
        raise SystemExit("Password must be between 12 and 128 characters.")

    with SessionLocal(bind=get_engine()) as db:
        if not reset_user_password(db, email, password):
            raise SystemExit("No account found for that email; no change was made.")
    print("Password updated. Sign in again with the new password.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Security risk management administration commands")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("create-admin", help="Create the first admin when the users table is empty")
    subparsers.add_parser("reset-password", help="Reset a user's password from the local database")
    args = parser.parse_args()

    if args.command == "create-admin":
        create_initial_admin()
    elif args.command == "reset-password":
        reset_password()


if __name__ == "__main__":
    main()
