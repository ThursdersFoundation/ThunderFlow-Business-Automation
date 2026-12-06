"""Dashboard aggregation endpoints."""

API = "/api/v1/dashboard"


def test_summary_requires_auth(client):
    assert client.get(f"{API}/summary").status_code == 401


def test_summary_counts(client, admin_headers, admin, demo_project, db_session):
    response = client.get(f"{API}/summary", headers=admin_headers)
    assert response.status_code == 200
    body = response.json()

    assert body["total_projects"] >= 1
    assert body["active_projects"] == body["by_status"].get("active", 0)
    assert body["my_projects"] >= 1
    assert body["total_users"] >= 2  # admin + teammate fixture user
    assert "recent_projects" in body
    assert "upcoming_deadlines" in body


def test_summary_tracks_overdue(client, db_session, admin_headers):
    from datetime import date, timedelta

    from app.core.constants import ProjectStatus
    from app.models.user import User
    from app.repositories.project_repository import project_repository

    owner = db_session.query(User).filter_by(role="admin").first()
    project_repository.create(
        db_session,
        {
            "name": "Late Delivery",
            "code": "LATE001",
            "status": ProjectStatus.ACTIVE.value,
            "owner_id": owner.id,
            "due_date": date.today() - timedelta(days=1),
        },
    )
    body = client.get(f"{API}/summary", headers=admin_headers).json()
    assert body["overdue_projects"] >= 1


def test_activity_feed_lists_recent_events(client, admin_headers, demo_project):
    response = client.get(f"{API}/activity", headers=admin_headers)
    assert response.status_code == 200
    actions = [item["action"] for item in response.json()]
    assert "project.created" in actions
    assert all(item.get("user_name") for item in response.json())


def test_activity_limit_param(client, admin_headers):
    response = client.get(f"{API}/activity", params={"limit": 3}, headers=admin_headers)
    assert response.status_code == 200
    assert len(response.json()) <= 3
