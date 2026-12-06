"""Safe background-task enqueueing.

The API enqueues tasks through this helper; when Celery/Redis is not
reachable (local dev without the worker stack, unit tests) the enqueue is
logged and skipped so the request never fails because of the broker.
"""

import logging

logger = logging.getLogger("thunderflow.workers")


def enqueue(task_name: str, /, **kwargs) -> bool:
    """Send ``task_name`` to the Celery broker; return True when queued."""
    try:
        from app.workers.celery_app import celery_app

        celery_app.send_task(task_name, kwargs=kwargs)
        return True
    except Exception as exc:  # broker down, celery missing, or tests
        logger.debug("Task %s not queued (%s); running inline fallback if any", task_name, exc)
        return False
