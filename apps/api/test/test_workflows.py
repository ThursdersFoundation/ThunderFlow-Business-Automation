"""Workflow tests: approval flow, automation rules, reports, onboarding."""

from app.core.constants import ProjectStatus
from app.core.exceptions import WorkflowError
from app.repositories.notification_repository import notification_repository
from app.repositories.project_repository import project_repository
from app.workflows import approval_workflow, automation_workflow, project_workflow, user_workflow
from app.workflows.project_workflow import ALLOWED_TRANSITIONS, validate_transition
from app.workflows.report_workflow import build_executive_summary, build_project_report
from app.core.exceptions import NotFoundError


def _make_project(db_session, admin, *, status=ProjectStatus.DRAFT.value, name="Flow Proj", code="FLOW1"):
    return project_repository.create(
        db_session, {"name": name, "code": code, "owner_id": admin.id, "status": status}
    )


# --- Lifecycle map -----------------------------------------------------------


def test_transition_map_covers_all_statuses():
    all_statuses = {status.value for status in ProjectStatus}
    assert set(ALLOWED_TRANSITIONS) == all_statuses
    assert ALLOWED_TRANSITIONS[ProjectStatus.ARCHIVED.value] == set()  # terminal


def test_validate_transition_allows_and_blocks():
    validate_transition("draft", "pending_approval")  # no exception
    validate_transition("active", "on_hold")
    try:
        validate_transition("completed", "active")
        raised = False
    except WorkflowError:
        raised = True
    assert raised


def test_same_transition_is_noop():
    validate_transition("draft", "draft")  # must not raise


# --- Approval workflow ----------------------------------------------------------


def test_submit_moves_draft_to_pending(db_session, admin):
    project = _make_project(db_session, admin)
    approval_workflow.submit(db_session, project, actor=admin)
    assert project.status == ProjectStatus.PENDING_APPROVAL.value


def test_submit_rejects_active_project(db_session, admin):
    project = _make_project(db_session, admin, status=ProjectStatus.ACTIVE.value)
    try:
        approval_workflow.submit(db_session, project, actor=admin)
        raised = False
    except WorkflowError:
        raised = True
    assert raised


def test_decide_approve_activates_and_notifies(db_session, admin):
    project = _make_project(db_session, admin)
    approval_workflow.submit(db_session, project, actor=admin)
    approval_workflow.decide(db_session, project, approved=True, comment="Go!", actor=admin)

    assert project.status == ProjectStatus.ACTIVE.value
    notifications = notification_repository.list_for_user(db_session, admin.id, size=50)[0]
    assert any(n.type == "approval" and "granted" in n.title for n in notifications)


def test_decide_reject_returns_to_draft(db_session, admin):
    project = _make_project(db_session, admin)
    approval_workflow.submit(db_session, project, actor=admin)
    approval_workflow.decide(db_session, project, approved=False, comment=None, actor=admin)
    assert project.status == ProjectStatus.DRAFT.value


def test_decide_requires_pending_state(db_session, admin):
    project = _make_project(db_session, admin, status=ProjectStatus.ACTIVE.value)
    try:
        approval_workflow.decide(db_session, project, approved=True, comment=None, actor=admin)
        raised = False
    except WorkflowError:
        raised = True
    assert raised


# --- Automation rules ------------------------------------------------------------


def test_default_rules_registered():
    rules = {rule["name"] for rule in automation_workflow.list_rules()}
    assert {"notify-owner-on-project-created", "celebrate-completion", "overdue-warning"} <= rules


def test_process_event_project_created_notifies_owner(db_session, admin):
    project = _make_project(db_session, admin, code="AUTOM1")
    before = notification_repository.unread_count(db_session, admin.id)
    executed = automation_workflow.process_event(
        db_session, "project.created", {"project_id": project.id, "owner_id": admin.id}
    )
    assert executed == 1
    after = notification_repository.unread_count(db_session, admin.id)
    assert after == before + 1


def test_celebration_only_fires_on_completion(db_session, admin):
    project = _make_project(db_session, admin, code="AUTOM2")
    before = notification_repository.unread_count(db_session, admin.id)
    automation_workflow.process_event(
        db_session, "project.status_changed",
        {"project_id": project.id, "from": "active", "to": "on_hold", "owner_id": admin.id},
    )
    # No congratulation notification must have been created for a non-completion event.
    assert notification_repository.unread_count(db_session, admin.id) == before


def test_broken_rule_does_not_break_event_processing(db_session, admin):
    from app.workflows.automation_workflow import AutomationRule, register_rule

    def broken(db, payload):
        raise RuntimeError("boom")

    register_rule(AutomationRule(name="broken-rule", trigger="project.created", action=broken))
    project = _make_project(db_session, admin, code="AUTOM3")
    executed = automation_workflow.process_event(
        db_session, "project.created", {"project_id": project.id, "owner_id": admin.id}
    )
    assert executed >= 1  # healthy rules still ran


# --- Status-change side effects ------------------------------------------------------


def test_on_status_changed_sets_completed_at_and_notifies(db_session, admin):
    project = _make_project(db_session, admin, status=ProjectStatus.ACTIVE.value, code="STATUS1")
    project_workflow.on_status_changed(
        db_session, project, old_status="active", new_status="completed", actor=admin
    )
    assert project.completed_at is not None
    notifications = notification_repository.list_for_user(db_session, admin.id, size=50)[0]
    assert any("completed" in n.message or "completed" in n.title for n in notifications)


# --- Reports ---------------------------------------------------------------------------


def test_project_report_structure(db_session, admin):
    project = _make_project(db_session, admin, code="REPRT1")
    report = build_project_report(db_session, project.id)
    assert report["project"]["code"] == "REPRT1"
    assert report["team"]["owner"] == admin.full_name
    assert report["project"]["status"] == ProjectStatus.DRAFT.value
    assert "timeline" in report and "generated_at" in report


def test_project_report_unknown_id_raises(db_session):
    try:
        build_project_report(db_session, 99999)
        raised = False
    except NotFoundError:
        raised = True
    assert raised


def test_executive_summary(db_session, admin):
    _make_project(db_session, admin, status=ProjectStatus.ACTIVE.value, code="EXEC1")
    summary = build_executive_summary(db_session)
    assert summary["totals"]["active"] >= 1
    assert 0 <= summary["completion_rate"] <= 100
    assert "overdue" in summary and "due_this_week" in summary


# --- Onboarding ---------------------------------------------------------------------------


def test_onboarding_creates_welcome_and_prefs(db_session, admin):
    from app.models.setting import Setting

    user_workflow.onboarding(db_session, admin)
    notifications = notification_repository.list_for_user(db_session, admin.id, size=10)[0]
    assert any("Welcome" in n.title for n in notifications)

    keys = {setting.key for setting in db_session.query(Setting).all()}
    assert f"prefs:{admin.email}:dashboard_view" in keys
    assert f"prefs:{admin.email}:email_digest" in keys
