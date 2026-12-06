"""Automation workflow — a lightweight rule engine.

Rules are ``(trigger, condition, action)`` triples registered per event.
``process_event`` executes every matching rule for an event; failures in a
single rule never break the caller. Default rules ship below and can be
extended at runtime via ``register_rule``.

Events fired by the platform:

* ``project.created``      → payload ``{"project_id", "owner_id"}``
* ``project.status_changed`` → payload ``{"project_id", "from", "to", "owner_id"}``
* ``project.overdue``      → payload ``{"project_id", "owner_id", "due_date"}``
"""

from dataclasses import dataclass, field
from typing import Any, Callable

from sqlalchemy.orm import Session

from app.core.logging import get_logger

logger = get_logger(__name__)

Handler = Callable[[Session, dict], Any]
Condition = Callable[[dict], bool]


@dataclass(frozen=True)
class AutomationRule:
    name: str
    trigger: str
    action: Handler
    description: str = ""
    condition: Condition | None = None
    enabled: bool = True


REGISTRY: dict[str, list[AutomationRule]] = {}
_defaults_registered = False


def register_rule(rule: AutomationRule) -> AutomationRule:
    REGISTRY.setdefault(rule.trigger, []).append(rule)
    return rule


def _rule_owner(payload: dict) -> int | None:
    owner_id = payload.get("owner_id")
    return int(owner_id) if owner_id is not None else None


# --- Default rule actions ------------------------------------------------------


def _notify_owner_of_automation(db: Session, payload: dict, *, title: str, message: str) -> None:
    from app.workflows.notification_workflow import dispatch
    from app.core.constants import NotificationType

    owner_id = _rule_owner(payload)
    if owner_id is None:
        return
    dispatch(db, user_ids=[owner_id], type_=NotificationType.INFO.value, title=title, message=message)


def _action_project_created(db: Session, payload: dict) -> None:
    _notify_owner_of_automation(
        db,
        payload,
        title="Automation: project registered",
        message=f"Project #{payload.get('project_id')} was registered with ThunderFlow automation.",
    )


def _action_project_completed(db: Session, payload: dict) -> None:
    if payload.get("to") != "completed":
        return
    _notify_owner_of_automation(
        db,
        payload,
        title="Automation: project completed 🎉",
        message=f"Project #{payload.get('project_id')} reached 100% and was marked completed.",
    )


def _action_project_overdue(db: Session, payload: dict) -> None:
    _notify_owner_of_automation(
        db,
        payload,
        title="Automation: project overdue",
        message=(
            f"Project #{payload.get('project_id')} passed its due date "
            f"({payload.get('due_date')}). Review the schedule or extend the deadline."
        ),
    )


def ensure_default_rules() -> None:
    """Idempotently register the built-in automation rules."""
    global _defaults_registered
    if _defaults_registered:
        return
    register_rule(AutomationRule(
        name="notify-owner-on-project-created",
        trigger="project.created",
        action=_action_project_created,
        description="Inform the owner that automation is tracking their new project",
    ))
    register_rule(AutomationRule(
        name="celebrate-completion",
        trigger="project.status_changed",
        action=_action_project_completed,
        description="Congratulate the owner when a project completes",
    ))
    register_rule(AutomationRule(
        name="overdue-warning",
        trigger="project.overdue",
        action=_action_project_overdue,
        description="Warn the owner when a project passes its due date",
    ))
    _defaults_registered = True


def process_event(db: Session, event: str, payload: dict) -> int:
    """Execute all enabled rules bound to ``event``; returns how many ran."""
    ensure_default_rules()
    executed = 0
    for rule in REGISTRY.get(event, []):
        if not rule.enabled:
            continue
        try:
            if rule.condition is not None and not rule.condition(payload):
                continue
            rule.action(db, payload)
            executed += 1
        except Exception:  # one broken rule must not break the request
            logger.exception("Automation rule %s failed for event %s", rule.name, event)
    if executed:
        logger.info("Automation event %s executed %d rule(s)", event, executed)
    return executed


def list_rules() -> list[dict]:
    ensure_default_rules()
    return [
        {
            "name": rule.name,
            "trigger": rule.trigger,
            "description": rule.description,
            "enabled": rule.enabled,
        }
        for rules in REGISTRY.values()
        for rule in rules
    ]
