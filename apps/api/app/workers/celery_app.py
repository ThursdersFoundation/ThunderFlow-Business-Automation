"""Celery application for ThunderFlow background work.

Start a worker:  ``celery -A app.workers.celery_app worker --loglevel=INFO``
Start the beat:  ``celery -A app.workers.celery_app beat --loglevel=INFO``
"""

from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "thunderflow",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=[
        "app.workers.email_worker",
        "app.workers.notification_worker",
        "app.workers.report_worker",
        "app.workers.automation_worker",
        "app.workers.scheduled_tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_routes={
        "send_email": {"queue": "email"},
        "send_notification_email": {"queue": "email"},
        "generate_report": {"queue": "reports"},
        "run_automation": {"queue": "automation"},
    },
    beat_schedule={
        "purge-expired-sessions": {
            "task": "purge_expired_sessions",
            "schedule": crontab(minute=0),  # hourly
        },
        "overdue-project-check": {
            "task": "check_overdue_projects",
            "schedule": crontab(minute="*/30"),  # every 30 minutes
        },
        "daily-executive-digest": {
            "task": "send_daily_digest",
            "schedule": crontab(hour=8, minute=0),  # 08:00 UTC daily
        },
    },
)
