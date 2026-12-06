"""Email sending task."""

from app.core.logging import get_logger
from app.workers.celery_app import celery_app

logger = get_logger("thunderflow.workers.email")


@celery_app.task(name="send_email", bind=True, max_retries=3, default_retry_delay=60)
def send_email(self, to_email: str, subject: str, html: str) -> dict:
    """Send an email through the SMTP integration with retries."""
    from app.integrations import email as email_integration

    result = email_integration.send_email(to_email=to_email, subject=subject, html=html)
    if not result.get("sent"):
        logger.warning("Email to %s not sent: %s", to_email, result.get("reason"))
    return result
