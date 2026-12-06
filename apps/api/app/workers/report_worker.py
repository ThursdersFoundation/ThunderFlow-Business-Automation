"""Report generation tasks."""

from app.core.logging import get_logger
from app.workers.celery_app import celery_app

logger = get_logger("thunderflow.workers.reports")


@celery_app.task(name="generate_project_report", bind=True, max_retries=2)
def generate_project_report(self, project_id: int, notify_owner: bool = True) -> dict:
    """Build a single-project report and optionally email it to the owner."""
    from app.database.connection import SessionLocal
    from app.workflows.report_workflow import build_project_report
    from app.workers.enqueue import enqueue

    with SessionLocal() as db:
        report = build_project_report(db, project_id)
        logger.info("Report generated for project %s", project_id)

        if notify_owner:
            owner_email = report["team"]["owner"]
            if owner_email:
                enqueue(
                    "send_email",
                    to_email=owner_email,
                    subject=f"ThunderFlow report — {report['project']['name']}",
                    html=f"<pre>{report['project']}</pre>",
                )
        return report


@celery_app.task(name="generate_executive_summary")
def generate_executive_summary() -> dict:
    from app.database.connection import SessionLocal
    from app.workflows.report_workflow import build_executive_summary

    with SessionLocal() as db:
        summary = build_executive_summary(db)
    logger.info("Executive summary generated: %s active projects", summary["totals"]["active"])
    return summary
