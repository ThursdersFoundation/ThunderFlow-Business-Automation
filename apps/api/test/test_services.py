"""Service-layer unit tests (no HTTP): auth rotation, project codes, settings."""

from app.core.constants import ProjectStatus
from app.core.exceptions import AuthenticationError, WorkflowError
from app.repositories.notification_repository import notification_repository
from app.repositories.project_repository import project_repository
from app.schemas.auth import LoginRequest, RegisterRequest
from app.services.auth_service import auth_service
from app.services.project_service import project_service
from app.services.settings_service import settings_service
from app.services.notification_service import notification_service


def test_authenticate_wrong_password_raises(db_session, admin):
    try:
        auth_service.authenticate(db_session, admin.email, "definitely-wrong")
        raised = False
    except AuthenticationError:
        raised = True
    assert raised


def test_password_change_requires_current_password(db_session, admin):
    try:
        auth_service.change_password(
            db_session, admin, current_password="wrong", new_password="NewPass123"
        )
        raised = False
    except AuthenticationError:
        raised = True
    assert raised


def test_password_change_rejects_same_password(db_session, admin):
    try:
        auth_service.change_password(
            db_session, admin, current_password="AdminPassw0rd", new_password="AdminPassw0rd"
        )
        raised = False
    except WorkflowError:
        raised = True
    assert raised


def test_register_then_login_roundtrip(db_session):
    user = auth_service.register(
        db_session,
        RegisterRequest(email="round@trip.test", password="RoundTrip1", full_name="Round Trip"),
    )
    tokens, logged_in = auth_service.login(
        db_session, LoginRequest(email="round@trip.test", password="RoundTrip1")
    )
    assert logged_in.id == user.id
    assert logged_in.last_login_at is not None
    assert tokens.access_token and tokens.refresh_token


def test_project_code_derivation_is_unique(db_session, admin):
    first = project_service.create_project(
        db_session, _project_payload("Lightning Bolt"), actor=admin
    )
    second = project_service.create_project(
        db_session, _project_payload("Lightning Bolt"), actor=admin
    )
    assert first.code == "LIGHTNINGB"
    assert second.code == "LIGHTNINGB-2"
    assert first.code != second.code


def _project_payload(name: str):
    from app.schemas.project import ProjectCreate

    return ProjectCreate(name=name)


def test_project_progress_clamped_by_schema(db_session, admin):
    from app.schemas.project import ProjectCreate

    try:
        project_service.create_project(db_session, ProjectCreate(name="Bad", progress=150), actor=admin)
        raised = False
    except Exception:
        raised = True  # pydantic ValidationError
    assert raised


def test_explicit_code_conflict_raises(db_session, admin):
    from app.core.exceptions import AlreadyExistsError
    from app.schemas.project import ProjectCreate

    project_service.create_project(db_session, ProjectCreate(name="Storm", code="STORM1"), actor=admin)
    try:
        project_service.create_project(
            db_session, ProjectCreate(name="Storm Two", code="storm1"), actor=admin
        )
        raised = False
    except AlreadyExistsError:
        raised = True
    assert raised


def test_status_transition_validation(db_session, admin):
    from app.workflows.project_workflow import validate_transition

    validate_transition(ProjectStatus.DRAFT.value, ProjectStatus.PENDING_APPROVAL.value)
    try:
        validate_transition(ProjectStatus.DRAFT.value, ProjectStatus.ACTIVE.value)
        raised = False
    except WorkflowError:
        raised = True
    assert raised


def test_settings_upsert_and_bulk(db_session, admin):
    created = settings_service.update_value(db_session, "org.region", "EU-West", actor=admin)
    assert created.value == "EU-West"

    updated = settings_service.update_value(db_session, "org.region", "US-East", actor=admin)
    assert updated.value == "US-East"

    results = settings_service.update_bulk(
        db_session,
        [{"key": "features.dark_mode", "value": True}, {"key": "org.name", "value": "ThunderFlow"}],
        actor=admin,
    )
    assert len(results) == 2
    assert settings_service.get_value(db_session, "org.name") == "ThunderFlow"


def test_settings_missing_key_raises(db_session, admin):
    from app.core.exceptions import NotFoundError

    try:
        settings_service.get_setting(db_session, "does.not.exist")
        raised = False
    except NotFoundError:
        raised = True
    assert raised


def test_announcement_reaches_all_active_users(db_session, admin, manager):
    count = notification_service.send_announcement(
        db_session,
        actor=admin,
        title="Maintenance window",
        message="Sunday 02:00 UTC",
        type_="announcement",
    )
    assert count == 1  # everyone except the admin actor
    assert notification_repository.unread_count(db_session, manager.id) >= 1


def test_overdue_projects_query(db_session, admin):
    from datetime import date, timedelta

    from app.core.constants import ProjectStatus

    project_repository.create(
        db_session,
        {"name": "Overdue One", "code": "OVER01", "owner_id": admin.id,
         "status": ProjectStatus.ACTIVE.value,
         "due_date": date.today() - timedelta(days=2)},
    )
    project_repository.create(
        db_session,
        {"name": "Future One", "code": "FUTR01", "owner_id": admin.id,
         "status": ProjectStatus.ACTIVE.value,
         "due_date": date.today() + timedelta(days=10)},
    )
    overdue = project_repository.overdue(db_session)
    assert [p.code for p in overdue] == ["OVER01"]
