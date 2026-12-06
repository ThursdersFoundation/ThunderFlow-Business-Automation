"""Project lifecycle workflow: transitions, events and notifications.

Transition map::

    DRAFT ──submit──▶ PENDING_APPROVAL ──approve──▶ ACTIVE ──complete──▶ COMPLETED
                        │                             │  ▲                  │
                        └─reject──▶ DRAFT             ▼  └─resume── ON_HOLD ◀─hold
                                                      └──▶ ARCHIVED (from any)
"""

from app.core.constants import AuditAction, ProjectStatus
from app.core.exceptions import WorkflowError
from app.repositories.audit_repository import audit_repository
from app.repositories.project_repository import project_repository

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    ProjectStatus.DRAFT.value: {
        ProjectStatus.PENDING_APPROVAL.value,
        ProjectStatus.ARCHIVED.value,
    },
    ProjectStatus.PENDING_APPROVAL.value: {
        ProjectStatus.ACTIVE.value,
        ProjectStatus.DRAFT.value,
        ProjectStatus.ARCHIVED.value,
    },
    ProjectStatus.ACTIVE.value: {
        ProjectStatus.ON_HOLD.value,
        ProjectStatus.COMPLETED.value,
        ProjectStatus.ARCHIVED.value,
    },
    ProjectStatus.ON_HOLD.value: {
        ProjectStatus.ACTIVE.value,
        ProjectStatus.ARCHIVED.value,
    },
    ProjectStatus.COMPLETED.value: {ProjectStatus.ARCHIVED.value},
    ProjectStatus.ARCHIVED.value: set(),
}


def validate_transition(current: str, new: str) -> None:
    """Raise ``WorkflowError`` unless ``current → new`` is allowed."""
    if current == new:
        return
    allowed = ALLOWED_TRANSITIONS.get(current, set())
    if new not in allowed:
        raise WorkflowError(
            f"Transition {current} → {new} is not allowed",
            details={"from": current, "to": new, "allowed": sorted(allowed)},
        )


def on_created(db, project, *, actor, ip: str | None = None, user_agent: str | None = None) -> None:
    """Audit + notify + automation hook after a project is created."""
    from app.workflows.notification_workflow import project_update
    from app.workflows.automation_workflow import process_event

    audit_repository.log(
        db,
        action=AuditAction.PROJECT_CREATED.value,
        resource_type="project",
        resource_id=project.id,
        user_id=actor.id,
        ip_address=ip,
        detail={"code": project.code, "name": project.name},
    )
    project_update(db, user_ids=[project.owner_id], project=project, event="created")
    process_event(db, "project.created", {"project_id": project.id, "owner_id": project.owner_id})


def on_status_changed(db, project, *, old_status: str, new_status: str, actor,
                      ip: str | None = None, user_agent: str | None = None) -> None:
    """Apply side effects of a status change."""
    from datetime import datetime

    from app.workflows.notification_workflow import project_update
    from app.workflows.automation_workflow import process_event

    if new_status == ProjectStatus.COMPLETED.value and project.completed_at is None:
        project_repository.update(db, db_obj=project, data={"completed_at": datetime.utcnow()})

    audit_repository.log(
        db,
        action=AuditAction.PROJECT_STATUS_CHANGED.value,
        resource_type="project",
        resource_id=project.id,
        user_id=actor.id,
        ip_address=ip,
        detail={"from": old_status, "to": new_status},
    )
    process_event(
        db,
        "project.status_changed",
        {"project_id": project.id, "from": old_status, "to": new_status, "owner_id": project.owner_id},
    )

    watchers = [project.owner_id] + [member.id for member in project.members]
    project_update(db, user_ids=watchers, project=project, event=f"status {old_status} → {new_status}")


def notify_overdue(db, project) -> int:
    """Called by the scheduled overdue check / automation rules."""
    from app.workflows.notification_workflow import project_update

    return project_update(
        db,
        user_ids=[project.owner_id],
        project=project,
        event="overdue",
    )
