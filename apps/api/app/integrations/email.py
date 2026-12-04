"""Email integration — plain smtplib with a graceful no-op when unconfigured."""

import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger("thunderflow.integrations.email")


def send_email(*, to_email: str, subject: str, html: str) -> dict:
    """Send an HTML email. When SMTP is not configured, log and no-op so the
    caller (API request, worker) never fails in local development."""
    if not settings.SMTP_HOST:
        logger.info("SMTP not configured — email to %s skipped (subject: %s)", to_email, subject)
        return {"sent": False, "reason": "smtp-not-configured"}

    message = MIMEMultipart("alternative")
    message["Subject"] = subject
    message["From"] = settings.SMTP_FROM
    message["To"] = to_email
    message.attach(MIMEText(html, "html", "utf-8"))

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
            if settings.SMTP_USE_TLS:
                server.starttls()
            if settings.SMTP_USER and settings.SMTP_PASSWORD:
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.sendmail(settings.SMTP_FROM, [to_email], message.as_string())
        logger.info("Email sent to %s (subject: %s)", to_email, subject)
        return {"sent": True}
    except (OSError, smtplib.SMTPException) as exc:
        logger.error("Email to %s failed: %s", to_email, exc)
        return {"sent": False, "reason": str(exc)}
