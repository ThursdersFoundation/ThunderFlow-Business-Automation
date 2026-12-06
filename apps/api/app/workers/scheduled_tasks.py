"""Scheduled (beat) maintenance tasks."""

from app.core.logging import get_logger
from app.workers.celery_app import celery_app

logger = get_logger("thunderflow.workers.scheduled")


@celery_app.task(name="purge_expired_sessions")
def purge_expired_sessions() -> int:
    """Hourly: drop auth sessions that expired more than a day ago."""
    from app.database.connection import SessionLocal
    from app.repositories.session_repository import session_repository

    with SessionLocal() as db:
        purged = session_repository.purge_expired(db)
    logger.info("Purged %d expired session(s)", purged)
    return purged


@celery_app.task(name="check_overdue_projects")
def check_overdue_projects() -> list[int]:
    """Every 30 min: find overdue projects and notify owners once per check."""
    from app.database.connection import SessionLocal
    from app.repositories.project_repository import project_repository
    from app.workflows.project_workflow import notify_overdue
    from app.workflows.automation_workflow import process_event

    with SessionLocal() as db:
        overdue = project_repository.overdue(db)
        notified: list[int] = []
        for project in overdue:
            notify_overdue(db, project)
            process_event(
                db,
                "project.overdue",
                {
                    "project_id": project.id,
                    "owner_id": project.owner_id,
                    "due_date": project.due_date.isoformat() if project.due_date else None,
                },
            )
            notified.append(project.id)
    logger.info("Overdue check complete: %d project(s) flagged", len(notified))
    return notified


@celery_app.task(name="send_daily_digest")
def send_daily_digest() -> dict:
    """08:00 UTC daily: executive summary to all active admins/managers."""
    from app.database.connection import SessionLocal
    from app.repositories.user_repository import user_repository
    from app.workflows.report_workflow import build_executive_summary
    from app.workers.enqueue import enqueue

    with SessionLocal() as db:
        summary = build_executive_summary(db)
        recipients = [
            user.email
            for user in user_repository.list_active(db)
            if user.role in ("admin", "manager")
        ]

    html = (
        "<h2>ThunderFlow daily digest ⚡</h2>"
        f"<p>Active projects: <b>{summary['totals']['active']}</b> — "
        f"completion rate: <b>{summary['completion_rate']}%</b></p>"
        f"<p>Overdue: {len(summary['overdue'])} — due this week: {len(summary['due_this_week'])}</p>"
    )
    queued = 0
    for email in recipients:
        if enqueue("send_email", to_email=email, subject="ThunderFlow daily digest", html=html):
            queued += 1
    logger.info("Daily digest queued for %d recipient(s)", queued)
    return {"recipients": len(recipients), "queued": queued}
