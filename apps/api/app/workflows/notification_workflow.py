"""Notification fan-out workflow: persist in-app notifications, queue emails."""

from app.core.constants import EMAIL_NOTIFICATION_TYPES, NotificationType
from app.core.logging import get_logger
from app.repositories.notification_repository import notification_repository

logger = get_logger(__name__)


def dispatch(db, *, user_ids: list[int], type_: str, title: str, message: str,
             related_type: str | None = None, related_id: int | None = None) -> int:
    """Create an in-app notification per user; queue emails for important types."""
    payloads = [
        {
            "user_id": user_id,
            "type": type_,
            "title": title,
            "message": message,
            "related_type": related_type,
            "related_id": related_id,
        }
        for user_id in dict.fromkeys(user_ids)
        if user_id is not None
    ]
    if not payloads:
        return 0

    created = notification_repository.create_bulk(db, payloads)

    if type_ in EMAIL_NOTIFICATION_TYPES:
        from app.workers import enqueue

        for notification in created:
            enqueue(
                "send_notification_email",
                to_email=None,  # resolved by the worker from notification_id
                notification_id=notification.id,
            )
    return len(created)


def welcome(db, user) -> int:
    """Welcome message for new accounts."""
    return dispatch(
        db,
        user_ids=[user.id],
        type_=NotificationType.SUCCESS.value,
        title="Welcome to ThunderFlow ⚡",
        message=(
            f"Hi {user.full_name}, your account is ready. "
            "Explore the dashboard to see live project analytics and automation."
        ),
    )


def project_update(db, *, user_ids: list[int], project, event: str) -> int:
    return dispatch(
        db,
        user_ids=user_ids,
        type_=NotificationType.PROJECT.value,
        title=f"Project {project.name}: {event}",
        message=(
            f"{project.name} ({project.code}) — {event}. "
            f"Current status: {project.status}, progress: {project.progress}%."
        ),
        related_type="project",
        related_id=project.id,
    )


def approval_update(db, *, user_ids: list[int], project, approved: bool, comment: str | None) -> int:
    return dispatch(
        db,
        user_ids=user_ids,
        type_=NotificationType.APPROVAL.value,
        title=f"Approval {'granted' if approved else 'rejected'}: {project.name}",
        message=(
            f"Project {project.name} ({project.code}) was "
            f"{'approved and activated' if approved else 'rejected'}"
            + (f' — "{comment}"' if comment else "")
            + "."
        ),
        related_type="project",
        related_id=project.id,
    )
