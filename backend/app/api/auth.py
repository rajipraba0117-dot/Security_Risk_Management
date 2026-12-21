from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, require_roles
from app.db.session import get_db
from app.models import AuditLog, User, UserRole
from app.schemas.auth import LoginRequest, TokenResponse, UserCreate, UserPublic, UserUpdate
from app.services.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/api/v1", tags=["authentication and users"])


def _get_user_or_404(db: Session, user_id: UUID) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    normalized_email = str(payload.email).strip().lower()
    user = db.scalar(select(User).where(User.email == normalized_email))
    if user is None or not verify_password(payload.password, user.password_hash) or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        access_token, expires_in = create_access_token(user.id)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    db.add(AuditLog(actor_id=user.id, action="auth.login", entity_type="user", entity_id=user.id))
    db.commit()
    return TokenResponse(access_token=access_token, expires_in=expires_in, user=UserPublic.model_validate(user))


@router.get("/auth/me", response_model=UserPublic)
def read_current_user(user: User = Depends(get_current_user)) -> User:
    return user


@router.get("/users", response_model=list[UserPublic])
def list_users(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> list[User]:
    return list(db.scalars(select(User).order_by(User.created_at, User.email).offset(offset).limit(limit)))


@router.post("/users", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> User:
    user = User(
        email=str(payload.email).strip().lower(),
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
        role=payload.role,
    )
    db.add(user)
    try:
        db.flush()
        db.add(AuditLog(actor_id=admin.id, action="user.created", entity_type="user", entity_id=user.id))
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="A user with this email already exists") from exc
    db.refresh(user)
    return user


@router.patch("/users/{user_id}", response_model=UserPublic)
def update_user(
    user_id: UUID,
    payload: UserUpdate,
    admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> User:
    user = _get_user_or_404(db, user_id)
    updates = payload.model_dump(exclude_unset=True)
    if user.id == admin.id and updates.get("is_active") is False:
        raise HTTPException(status_code=400, detail="You cannot deactivate your own account")

    if user.role == UserRole.ADMIN and (
        updates.get("is_active") is False or updates.get("role") not in (None, UserRole.ADMIN)
    ):
        other_active_admins = db.scalar(
            select(User.id)
            .where(User.role == UserRole.ADMIN, User.is_active.is_(True), User.id != user.id)
            .limit(1)
        )
        if other_active_admins is None:
            raise HTTPException(status_code=400, detail="The last active admin cannot be removed or demoted")

    for field, value in updates.items():
        setattr(user, field, value)
    db.add(AuditLog(
        actor_id=admin.id,
        action="user.updated",
        entity_type="user",
        entity_id=user.id,
        details={"changed_fields": sorted(updates)},
    ))
    db.commit()
    db.refresh(user)
    return user
