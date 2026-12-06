"""Notification-related tasks: email mirror of an in-app notification."""

from app.core.logging import get_logger
from app.workers.celery_app import celery_app

logger = get_logger("thunderflow.workers.notifications")


@celery_app.task(name="send_notification_email", bind=True, max_retries=3)
def send_notification_email(self, notification_id: int, to_email: str | None = None) -> dict:
    """Render + send the email twin of an in-app notification."""
    from app.database.connection import SessionLocal
    from app.repositories.notification_repository import notification_repository
    from app.repositories.user_repository import user_repository
    from app.integrations.email import send_email

    with SessionLocal() as db:
        notification = notification_repository.get(db, notification_id)
        if notification is None:
            logger.warning("Notification %s vanished before email dispatch", notification_id)
            return {"sent": False, "reason": "notification-not-found"}

        if to_email is None:
            recipient = user_repository.get(db, notification.user_id)
            to_email = recipient.email if recipient else None
        if not to_email:
            return {"sent": False, "reason": "no-recipient-email"}

        html = (
            f"<h2>{notification.title}</h2>"
            f"<p>{notification.message}</p>"
            f"<p style='color:#888'>ThunderFlow Business Automation</p>"
        )
        return send_email(to_email=to_email, subject=notification.title, html=html)
