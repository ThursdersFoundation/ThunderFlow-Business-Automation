"""User lifecycle workflow: onboarding pipeline for new accounts."""

from app.core.constants import AuditAction
from app.repositories.audit_repository import audit_repository
from app.repositories.settings_repository import settings_repository


def onboarding(db, user) -> None:
    """Run the onboarding pipeline: welcome notification, default preferences, audit trail."""
    from app.workflows.notification_workflow import welcome

    welcome(db, user)

    # Seed personal default preferences (idempotent per-user keys).
    settings_repository.upsert(
        db,
        key=f"prefs:{user.email}:dashboard_view",
        value="overview",
        category="preferences",
        updated_by=user.id,
    )
    settings_repository.upsert(
        db,
        key=f"prefs:{user.email}:email_digest",
        value=True,
        category="preferences",
        updated_by=user.id,
    )

    audit_repository.log(
        db,
        action="user.onboarded",
        resource_type="user",
        resource_id=user.id,
        user_id=user.id,
        detail={"welcome_sent": True, "defaults_seeded": True},
    )
