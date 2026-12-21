from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.api.dependencies import get_current_user
from app.db.session import get_db
from app.models import AuditLog, Project, ProjectMember, ProjectRole, ProjectStatus, User, UserRole
from app.schemas.projects import (
    ProjectCreate,
    ProjectMemberCreate,
    ProjectMemberPublic,
    ProjectPublic,
    ProjectUpdate,
)

router = APIRouter(prefix="/api/v1/projects", tags=["projects"])


def _get_accessible_project(db: Session, project_id: UUID, user: User) -> Project:
    project = db.scalar(
        select(Project)
        .where(
            Project.id == project_id,
            or_(
                Project.owner_id == user.id,
                Project.members.any(ProjectMember.user_id == user.id),
            ),
        )
    ) if user.role != UserRole.ADMIN else db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def _require_project_manager(db: Session, project: Project, user: User) -> None:
    if user.role == UserRole.ADMIN or project.owner_id == user.id:
        return
    membership = db.get(ProjectMember, (project.id, user.id))
    if membership is None or membership.role != ProjectRole.PROJECT_MANAGER:
        raise HTTPException(status_code=403, detail="Project manager permission required")


@router.post("", response_model=ProjectPublic, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Project:
    if user.role not in (UserRole.ADMIN, UserRole.PROJECT_MANAGER):
        raise HTTPException(status_code=403, detail="Only admins and project managers can create projects")

    project = Project(
        name=payload.name,
        description=payload.description,
        status=ProjectStatus.PLANNING,
        owner_id=user.id,
    )
    db.add(project)
    db.flush()
    db.add(ProjectMember(project_id=project.id, user_id=user.id, role=ProjectRole.PROJECT_MANAGER))
    db.add(AuditLog(
        actor_id=user.id,
        action="project.created",
        entity_type="project",
        entity_id=project.id,
        details={"name": project.name},
    ))
    db.commit()
    db.refresh(project)
    return project


@router.get("", response_model=list[ProjectPublic])
def list_projects(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Project]:
    statement = select(Project).order_by(Project.created_at.desc(), Project.id)
    if user.role != UserRole.ADMIN:
        statement = statement.where(
            or_(
                Project.owner_id == user.id,
                Project.members.any(ProjectMember.user_id == user.id),
            )
        )
    return list(db.scalars(statement.offset(offset).limit(limit)))


@router.get("/{project_id}", response_model=ProjectPublic)
def get_project(
    project_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Project:
    return _get_accessible_project(db, project_id, user)


@router.patch("/{project_id}", response_model=ProjectPublic)
def update_project(
    project_id: UUID,
    payload: ProjectUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Project:
    project = _get_accessible_project(db, project_id, user)
    _require_project_manager(db, project, user)
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(project, field, value)
    db.add(AuditLog(
        actor_id=user.id,
        action="project.updated",
        entity_type="project",
        entity_id=project.id,
        details={"changed_fields": sorted(updates)},
    ))
    db.commit()
    db.refresh(project)
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    project = _get_accessible_project(db, project_id, user)
    if user.role != UserRole.ADMIN and project.owner_id != user.id:
        raise HTTPException(status_code=403, detail="Only an admin or project owner can delete a project")

    project_id_for_audit = project.id
    db.delete(project)
    db.add(AuditLog(
        actor_id=user.id,
        action="project.deleted",
        entity_type="project",
        entity_id=project_id_for_audit,
        details={"name": project.name},
    ))
    db.commit()


@router.get("/{project_id}/members", response_model=list[ProjectMemberPublic])
def list_project_members(
    project_id: UUID,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ProjectMember]:
    _get_accessible_project(db, project_id, user)
    statement = (
        select(ProjectMember)
        .options(selectinload(ProjectMember.user))
        .where(ProjectMember.project_id == project_id)
        .order_by(ProjectMember.joined_at, ProjectMember.user_id)
        .offset(offset)
        .limit(limit)
    )
    return list(db.scalars(statement))


@router.post(
    "/{project_id}/members",
    response_model=ProjectMemberPublic,
    status_code=status.HTTP_201_CREATED,
)
def add_project_member(
    project_id: UUID,
    payload: ProjectMemberCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectMember:
    project = _get_accessible_project(db, project_id, user)
    _require_project_manager(db, project, user)
    member_user = db.get(User, payload.user_id)
    if member_user is None or not member_user.is_active:
        raise HTTPException(status_code=404, detail="Active user not found")
    if db.get(ProjectMember, (project.id, member_user.id)) is not None:
        raise HTTPException(status_code=409, detail="User is already a project member")

    membership = ProjectMember(project_id=project.id, user_id=member_user.id, role=payload.role)
    db.add(membership)
    db.add(AuditLog(
        actor_id=user.id,
        action="project.member_added",
        entity_type="project",
        entity_id=project.id,
        details={"member_id": str(member_user.id), "role": payload.role.value},
    ))
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="User is already a project member") from exc
    return db.scalar(
        select(ProjectMember)
        .options(selectinload(ProjectMember.user))
        .where(ProjectMember.project_id == project.id, ProjectMember.user_id == member_user.id)
    )


@router.delete("/{project_id}/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_project_member(
    project_id: UUID,
    member_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    project = _get_accessible_project(db, project_id, user)
    _require_project_manager(db, project, user)
    if member_id == project.owner_id:
        raise HTTPException(status_code=400, detail="The project owner cannot be removed from the project")
    membership = db.get(ProjectMember, (project.id, member_id))
    if membership is None:
        raise HTTPException(status_code=404, detail="Project member not found")

    db.add(AuditLog(
        actor_id=user.id,
        action="project.member_removed",
        entity_type="project",
        entity_id=project.id,
        details={"member_id": str(member_id)},
    ))
    db.delete(membership)
    db.commit()
