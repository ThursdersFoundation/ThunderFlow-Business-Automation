"""Seed script — demo data for local development and screenshots.

Run standalone:  ``python -m app.database.seed``
Or set ``SEED_ON_START=true`` to run it during app startup.
"""

from app.core.constants import (
    AuditAction,
    NotificationType,
    ProjectPriority,
    ProjectStatus,
    Role,
)
from app.core.logging import configure_logging, get_logger
from app.core.security import hash_password
from app.database.base import utcnow
from app.models.audit_log import AuditLog
from app.models.notification import Notification
from app.models.project import Project
from app.models.setting import Setting
from app.models.user import User
from app.repositories.project_repository import project_repository
from sqlalchemy.orm import Session

logger = get_logger("thunderflow.seed")

DEFAULT_ADMIN_PASSWORD = "ThunderAdmin!2024"
DEFAULT_MEMBER_PASSWORD = "ThunderFlow!2024"


def seed_database(db: Session) -> bool:
    """Idempotent seed: no-op when users already exist."""
    if db.query(User).count() > 0:
        return False

    users = {
        "admin": User(
            email="admin@thunderflow.io",
            hashed_password=hash_password(DEFAULT_ADMIN_PASSWORD),
            full_name="Ada Storm",
            role=Role.ADMIN.value,
        ),
        "manager": User(
            email="manager@thunderflow.io",
            hashed_password=hash_password(DEFAULT_MEMBER_PASSWORD),
            full_name="Reed Volt",
            role=Role.MANAGER.value,
        ),
        "member": User(
            email="member@thunderflow.io",
            hashed_password=hash_password(DEFAULT_MEMBER_PASSWORD),
            full_name="Iris Bolt",
            role=Role.MEMBER.value,
        ),
        "viewer": User(
            email="viewer@thunderflow.io",
            hashed_password=hash_password(DEFAULT_MEMBER_PASSWORD),
            full_name="Sam Cloud",
            role=Role.VIEWER.value,
        ),
    }
    db.add_all(users.values())
    db.flush()

    today = utcnow().date()
    projects = [
        Project(
            name="Customer Portal Revamp",
            code="CUSTPORT",
            description="Modern self-service portal with billing and support views.",
            status=ProjectStatus.ACTIVE.value,
            priority=ProjectPriority.HIGH.value,
            owner_id=users["manager"].id,
            progress=65,
            budget=120000,
        ),
        Project(
            name="Workflow Engine v2",
            code="WFAUTOM",
            description="Rule-based business automation: triggers, conditions, actions.",
            status=ProjectStatus.ACTIVE.value,
            priority=ProjectPriority.CRITICAL.value,
            owner_id=users["admin"].id,
            progress=40,
            budget=250000,
        ),
        Project(
            name="Mobile Companion App",
            code="MOBAPP",
            description="Cross-platform mobile client with push notifications.",
            status=ProjectStatus.DRAFT.value,
            priority=ProjectPriority.MEDIUM.value,
            owner_id=users["member"].id,
            progress=10,
        ),
        Project(
            name="Billing Migration",
            code="BILLMIG",
            description="Move invoicing to the new payment provider.",
            status=ProjectStatus.PENDING_APPROVAL.value,
            priority=ProjectPriority.HIGH.value,
            owner_id=users["manager"].id,
            progress=25,
        ),
        Project(
            name="Analytics Rollup",
            code="ANALYTIX",
            description="Executive dashboards and scheduled digests.",
            status=ProjectStatus.COMPLETED.value,
            priority=ProjectPriority.LOW.value,
            owner_id=users["admin"].id,
            progress=100,
            completed_at=utcnow(),
        ),
    ]
    db.add_all(projects)
    db.flush()

    project_repository.add_member(db, projects[0], users["member"])
    project_repository.add_member(db, projects[1], users["member"])
    project_repository.add_member(db, projects[1], users["viewer"])

    db.add_all(
        [
            Notification(
                user_id=users["manager"].id,
                type=NotificationType.APPROVAL.value,
                title="Approval requested: Billing Migration",
                message="BILLMIG is waiting for your approval.",
            ),
            Notification(
                user_id=users["member"].id,
                type=NotificationType.PROJECT.value,
                title="Welcome to ThunderFlow ⚡",
                message="Your workspace is ready — explore the dashboard.",
            ),
        ]
    )

    db.add_all(
        [
            Setting(key="org.name", value="ThunderFlow", category="organization"),
            Setting(key="features.automation", value=True, category="features"),
            Setting(key="features.email_digest", value=True, category="features"),
            Setting(key="dashboard.refresh_seconds", value=30, category="dashboard"),
        ]
    )

    db.add_all(
        [
            AuditLog(
                action=AuditAction.PROJECT_CREATED.value,
                resource_type="project",
                resource_id=str(projects[0].id),
                user_id=users["manager"].id,
                detail={"seed": True},
            )
        ]
    )

    db.commit()
    logger.info(
        "Seeded %d users, %d projects, settings and notifications",
        len(users), len(projects),
    )
    return True


def main() -> None:
    configure_logging("INFO")
    from app.database.connection import SessionLocal

    with SessionLocal() as db:
        if seed_database(db):
            print("Seed complete — login with admin@thunderflow.io / ThunderAdmin!2024")
        else:
            print("Seed skipped — data already present")


if __name__ == "__main__":
    main()
