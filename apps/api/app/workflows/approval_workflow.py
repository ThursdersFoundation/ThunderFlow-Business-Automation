"""Approval workflow: submit for review, approve or reject."""

from sqlalchemy.orm import Session

from app.core.constants import AuditAction, ProjectStatus
from app.core.exceptions import WorkflowError
from app.models.user import User
from app.repositories.audit_repository import audit_repository
from app.repositories.project_repository import project_repository
from app.workflows.project_workflow import validate_transition


def submit(db: Session, project, *, actor: User, ip: str | None = None, user_agent: str | None = None) -> None:
    """Move a draft project into the pending-approval queue."""
    if project.owner_id != actor.id and actor.role not in ("admin", "manager"):
        raise WorkflowError("Only the project owner (or a manager/admin) can submit for approval")

    validate_transition(project.status, ProjectStatus.PENDING_APPROVAL.value)
    project_repository.update(db, db_obj=project, data={"status": ProjectStatus.PENDING_APPROVAL.value})
    audit_repository.log(
        db,
        action=AuditAction.PROJECT_APPROVAL_SUBMITTED.value,
        resource_type="project",
        resource_id=project.id,
        user_id=actor.id,
        ip_address=ip,
        detail={"code": project.code},
    )

    from app.workflows.notification_workflow import project_update

    # Notify managers/admins (potential approvers) and the owner.
    approvers = [
        user.id
        for user in db.query(User).filter(User.role.in_(["admin", "manager"]), User.is_active.is_(True)).all()
    ]
    project_update(db, user_ids=approvers + [project.owner_id], project=project, event="submitted for approval")


def decide(db: Session, project, *, approved: bool, comment: str | None, actor: User,
           ip: str | None = None, user_agent: str | None = None) -> None:
    """Approve (→ ACTIVE) or reject (→ DRAFT) a pending project."""
    if project.status != ProjectStatus.PENDING_APPROVAL.value:
        raise WorkflowError("Only projects pending approval can be decided")

    new_status = ProjectStatus.ACTIVE.value if approved else ProjectStatus.DRAFT.value
    project_repository.update(db, db_obj=project, data={"status": new_status})

    audit_repository.log(
        db,
        action=(AuditAction.PROJECT_APPROVED if approved else AuditAction.PROJECT_REJECTED).value,
        resource_type="project",
        resource_id=project.id,
        user_id=actor.id,
        ip_address=ip,
        detail={"comment": comment, "new_status": new_status},
    )

    from app.workflows.notification_workflow import approval_update

    approval_update(db, user_ids=[project.owner_id], project=project, approved=approved, comment=comment)
