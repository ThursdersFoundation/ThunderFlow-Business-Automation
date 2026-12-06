"""Repository-layer tests: generic CRUD, filtering, aggregations."""

from app.repositories.audit_repository import audit_repository
from app.repositories.notification_repository import notification_repository
from app.repositories.project_repository import project_repository
from app.repositories.session_repository import session_repository
from app.repositories.user_repository import user_repository
from app.repositories.settings_repository import settings_repository


def test_base_repository_crud_roundtrip(db_session):
    created = user_repository.create(
        db_session,
        {"email": "crud@repo.test", "hashed_password": "x", "full_name": "CRUD"},
    )
    fetched = user_repository.get(db_session, created.id)
    assert fetched is not None and fetched.email == "crud@repo.test"

    updated = user_repository.update(db_session, db_obj=fetched, data={"full_name": "CRUD2"})
    assert updated.full_name == "CRUD2"

    assert user_repository.exists(db_session, email="crud@repo.test")
    removed = user_repository.remove(db_session, entity_id=created.id)
    assert removed is not None
    assert user_repository.get(db_session, created.id) is None


def test_get_multi_filters_and_pagination(db_session, admin):
    for index in range(5):
        project_repository.create(
            db_session,
            {"name": f"Pag {index}", "code": f"PAG{index:02d}", "owner_id": admin.id},
        )
    page1, total = project_repository.get_multi(db_session, page=1, size=3, order_by="name")
    assert len(page1) == 3
    assert total == 5
    assert [p.name for p in page1] == ["Pag 0", "Pag 1", "Pag 2"]

    filtered, ftotal = project_repository.get_multi(
        db_session, filters={"code": "PAG03"}, order_by="name"
    )
    assert ftotal == 1 and filtered[0].code == "PAG03"


def test_user_get_by_email_case_insensitive(db_session):
    user_repository.create(
        db_session, {"email": "Mixed@Case.Test", "hashed_password": "x", "full_name": "M"}
    )
    found = user_repository.get_by_email(db_session, "mixed@case.test")
    assert found is not None


def test_project_overdue_and_due_within(db_session, admin):
    from datetime import date, timedelta

    from app.core.constants import ProjectStatus

    overdue = project_repository.create(
        db_session,
        {"name": "Overdue", "code": "ODUE1", "owner_id": admin.id,
         "status": ProjectStatus.ACTIVE.value, "due_date": date.today() - timedelta(days=1)},
    )
    soon = project_repository.create(
        db_session,
        {"name": "Soon", "code": "SOON1", "owner_id": admin.id,
         "status": ProjectStatus.ACTIVE.value, "due_date": date.today() + timedelta(days=5)},
    )
    completed = project_repository.create(
        db_session,
        {"name": "Past but done", "code": "PDONE1", "owner_id": admin.id,
         "status": ProjectStatus.COMPLETED.value, "due_date": date.today() - timedelta(days=9)},
    )
    assert [p.code for p in project_repository.overdue(db_session)] == ["ODUE1"]
    assert [p.code for p in project_repository.due_within(db_session, days=14)] == ["SOON1"]
    assert overdue.is_overdue and not completed.is_overdue


def test_project_status_and_priority_counts(db_session, admin):
    from app.core.constants import ProjectPriority, ProjectStatus

    project_repository.create(db_session, {"name": "A", "code": "AA01", "owner_id": admin.id,
                                           "status": ProjectStatus.ACTIVE.value})
    project_repository.create(db_session, {"name": "B", "code": "AA02", "owner_id": admin.id,
                                           "status": ProjectStatus.DRAFT.value,
                                           "priority": ProjectPriority.CRITICAL.value})
    status_counts = project_repository.status_counts(db_session)
    priority_counts = project_repository.priority_counts(db_session)
    assert status_counts["active"] == 1 and status_counts["draft"] == 1
    assert priority_counts["critical"] == 1


def test_notification_unread_flow(db_session, admin):
    notification_repository.create_bulk(
        db_session,
        [
            {"user_id": admin.id, "type": "info", "title": "T1", "message": "M1"},
            {"user_id": admin.id, "type": "info", "title": "T2", "message": "M2"},
        ],
    )
    assert notification_repository.unread_count(db_session, admin.id) == 2

    notifications, total = notification_repository.list_for_user(db_session, admin.id, page=1, size=1)
    assert total == 2 and len(notifications) == 1

    notification_repository.mark_all_read(db_session, admin.id)
    assert notification_repository.unread_count(db_session, admin.id) == 0


def test_audit_log_timeline(db_session, admin):
    audit_repository.log(db_session, action="project.created", resource_type="project",
                         resource_id=42, user_id=admin.id, detail={"v": 1})
    audit_repository.log(db_session, action="project.updated", resource_type="project",
                         resource_id=42, user_id=admin.id)

    timeline = audit_repository.timeline_for_resource(db_session, "project", 42)
    assert len(timeline) == 2
    assert timeline[0][0].action == "project.updated"  # most recent first
    assert timeline[0][1] == admin.full_name


def test_session_repository_expiry_and_revocation(db_session, admin):
    from datetime import datetime, timedelta

    from app.core.security import hash_token

    live = session_repository.create(
        db_session,
        {"user_id": admin.id, "refresh_token_hash": hash_token("live-token"),
         "expires_at": datetime.utcnow() + timedelta(days=1)},
    )
    expired = session_repository.create(
        db_session,
        {"user_id": admin.id, "refresh_token_hash": hash_token("old-token"),
         "expires_at": datetime.utcnow() - timedelta(days=1)},
    )
    assert session_repository.get_valid(db_session, hash_token("live-token")) is not None
    assert session_repository.get_valid(db_session, hash_token("old-token")) is None

    session_repository.revoke(db_session, live)
    assert session_repository.get_valid(db_session, hash_token("live-token")) is None

    session_repository.revoke_all_for_user(db_session, admin.id)
    assert live.is_revoked and expired.expires_at < datetime.utcnow()


def test_settings_repository_dict(db_session):
    settings_repository.upsert(db_session, key="a.b", value=1)
    settings_repository.upsert(db_session, key="c.d", value={"nested": True})
    snapshot = settings_repository.as_dict(db_session)
    assert snapshot["a.b"] == 1
    assert snapshot["c.d"] == {"nested": True}
