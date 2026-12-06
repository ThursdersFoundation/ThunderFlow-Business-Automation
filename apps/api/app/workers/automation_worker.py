"""Automation task runner — executes rule-engine events off the request path."""

from app.core.logging import get_logger
from app.workers.celery_app import celery_app

logger = get_logger("thunderflow.workers.automation")


@celery_app.task(name="run_automation")
def run_automation(event: str, payload: dict) -> int:
    """Run all automation rules bound to ``event`` inside a worker session."""
    from app.database.connection import SessionLocal
    from app.workflows.automation_workflow import process_event

    with SessionLocal() as db:
        executed = process_event(db, event, payload)
    logger.info("Automation event %s → %d rule(s) executed", event, executed)
    return executed
