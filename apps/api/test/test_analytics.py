"""Analytics endpoints — aggregations match the seeded/created data."""

ANALYTICS = "/api/v1/analytics"


def test_project_analytics_shape(client, admin_headers, demo_project):
    response = client.get(f"{ANALYTICS}/projects", headers=admin_headers)
    assert response.status_code == 200
    body = response.json()

    assert body["total_projects"] >= 1
    assert body["period_days"] == 90
    assert 0 <= body["completion_rate"] <= 100
    assert 0 <= body["avg_progress"] <= 100
    assert len(body["monthly"]) == 6
    assert set(body["by_status"]) <= {"draft", "pending_approval", "active", "on_hold", "completed", "archived"}
    assert {"label", "created", "completed"} == set(body["monthly"][0])


def test_completion_rate_math(client, admin_headers, db_session, admin):
    from app.core.constants import ProjectStatus
    from app.repositories.project_repository import project_repository

    project_repository.create(
        db_session, {"name": "Done Deal", "code": "DONE01", "owner_id": admin.id,
                     "status": ProjectStatus.COMPLETED.value, "progress": 100}
    )
    project_repository.create(
        db_session, {"name": "Open Work", "code": "OPEN01", "owner_id": admin.id,
                     "status": ProjectStatus.ACTIVE.value, "progress": 50}
    )
    body = client.get(f"{ANALYTICS}/projects", headers=admin_headers).json()
    total = body["total_projects"]
    completed = body["by_status"].get("completed", 0)
    expected = round(completed / total * 100, 1) if total else 0.0
    assert body["completion_rate"] == expected


def test_period_days_parameter(client, admin_headers):
    response = client.get(f"{ANALYTICS}/projects", params={"period_days": 180}, headers=admin_headers)
    assert response.json()["period_days"] == 180


def test_user_analytics(client, admin_headers):
    response = client.get(f"{ANALYTICS}/users", headers=admin_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["total_users"] == body["active_users"]
    assert "admin" in body["by_role"]
    assert isinstance(body["top_project_owners"], list)


def test_members_can_read_analytics(client, member_headers):
    assert client.get(f"{ANALYTICS}/projects", headers=member_headers).status_code == 200


def test_viewer_cannot_read_analytics(client, admin_headers):
    client.post(
        "/api/v1/users",
        json={"email": "viewer2@x.test", "password": "Viewer2Pass", "full_name": "V2", "role": "viewer"},
        headers=admin_headers,
    )
    login = client.post("/api/v1/auth/login", json={"email": "viewer2@x.test", "password": "Viewer2Pass"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    assert client.get(f"{ANALYTICS}/projects", headers=headers).status_code == 403
