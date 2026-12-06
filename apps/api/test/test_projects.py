"""Project endpoints: CRUD, lifecycle transitions, membership, approvals."""

API = "/api/v1/projects"


def test_member_can_create_project(client, member_headers):
    response = client.post(
        API, json={"name": "Mobile App"}, headers=member_headers
    )
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "draft"
    assert body["code"] == "MOBILEAPP"
    assert body["owner_name"] == "Iris Bolt"


def test_project_code_auto_uniqueness(client, member_headers):
    first = client.post(API, json={"name": "Alpha Launch"}, headers=member_headers).json()
    second = client.post(API, json={"name": "Alpha Launch"}, headers=member_headers).json()
    assert first["code"] == "ALPHALAUNC"
    assert second["code"] == "ALPHALAUNC-2"


def test_duplicate_code_rejected(client, member_headers):
    client.post(API, json={"name": "Gamma", "code": "GAMMA1"}, headers=member_headers)
    response = client.post(API, json={"name": "Gamma Two", "code": "gamma1"}, headers=member_headers)
    assert response.status_code == 409


def test_list_and_filter_projects(client, member_headers, demo_project):
    listed = client.get(API, headers=member_headers)
    assert listed.status_code == 200
    assert listed.json()["meta"]["total"] >= 1

    filtered = client.get(API, params={"status_filter": "draft"}, headers=member_headers)
    assert all(item["status"] == "draft" for item in filtered.json()["items"])


def test_search_projects(client, member_headers, demo_project):
    response = client.get(API, params={"q": "portal"}, headers=member_headers)
    assert response.status_code == 200
    assert any("Customer Portal" in item["name"] for item in response.json()["items"])


def test_invalid_status_transition_rejected(client, member_headers, demo_project):
    project_id = demo_project["id"]
    response = client.patch(
        f"{API}/{project_id}", json={"status": "completed"}, headers=member_headers
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "WORKFLOW_VIOLATION"


def test_progress_update_and_completion(client, admin_headers, demo_project):
    project_id = demo_project["id"]
    # draft → pending → active → completed follows the workflow map
    assert client.post(f"{API}/{project_id}/submit-approval", headers=admin_headers).status_code == 200
    assert (
        client.post(f"{API}/{project_id}/approval", json={"approved": True}, headers=admin_headers).status_code
        == 200
    )
    updated = client.patch(f"{API}/{project_id}", json={"progress": 100}, headers=admin_headers)
    assert updated.status_code == 200
    completed = client.patch(f"{API}/{project_id}", json={"status": "completed"}, headers=admin_headers)
    assert completed.status_code == 200
    assert completed.json()["completed_at"] is not None


def test_members_add_and_remove(client, admin_headers, demo_project):
    project_id = demo_project["id"]
    added = client.post(
        f"{API}/{project_id}/members", json={"user_id": 1, "role": "reviewer"}, headers=admin_headers
    )
    assert added.status_code == 200

    duplicate = client.post(
        f"{API}/{project_id}/members", json={"user_id": 1}, headers=admin_headers
    )
    assert duplicate.status_code == 400

    # Remove the teammate (id 2, added by the fixture) — the owner (id 1) is protected.
    removed = client.delete(f"{API}/{project_id}/members/2", headers=admin_headers)
    assert removed.status_code == 200
    missing = client.delete(f"{API}/{project_id}/members/2", headers=admin_headers)
    assert missing.status_code == 404


def test_owner_cannot_be_removed(client, admin_headers, demo_project):
    project_id = demo_project["id"]
    owner_id = demo_project["owner_id"]
    response = client.delete(f"{API}/{project_id}/members/{owner_id}", headers=admin_headers)
    assert response.status_code == 400


def test_approval_flow_reject(client, admin_headers, demo_project):
    project_id = demo_project["id"]
    assert client.post(f"{API}/{project_id}/submit-approval", headers=admin_headers).status_code == 200
    rejected = client.post(
        f"{API}/{project_id}/approval",
        json={"approved": False, "comment": "Needs scoping"},
        headers=admin_headers,
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "draft"


def test_viewers_cannot_create_projects(client, admin_headers):
    created = client.post(
        "/api/v1/users",
        json={"email": "viewer@x.test", "password": "ViewerPass1", "full_name": "View", "role": "viewer"},
        headers=admin_headers,
    )
    assert created.status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": "viewer@x.test", "password": "ViewerPass1"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    assert client.post(API, json={"name": "Nope"}, headers=headers).status_code == 403


def test_active_project_cannot_be_deleted(client, admin_headers, demo_project):
    project_id = demo_project["id"]
    client.post(f"{API}/{project_id}/submit-approval", headers=admin_headers)
    client.post(f"{API}/{project_id}/approval", json={"approved": True}, headers=admin_headers)
    assert client.delete(f"{API}/{project_id}", headers=admin_headers).status_code == 400


def test_overdue_endpoint(client, db_session, admin_headers):
    from datetime import date, timedelta

    from app.core.constants import ProjectStatus
    from app.repositories.project_repository import project_repository
    from app.repositories.user_repository import user_repository

    owner = user_repository.get_by_email(db_session, "admin@test.thunderflow")
    project_repository.create(
        db_session,
        {
            "name": "Ancient Task",
            "code": "OLDPROJ",
            "status": ProjectStatus.ACTIVE.value,
            "owner_id": owner.id,
            "due_date": date.today() - timedelta(days=3),
        },
    )
    response = client.get(f"{API}/overdue", headers=admin_headers)
    assert response.status_code == 200
    assert any(item["code"] == "OLDPROJ" for item in response.json())


def test_mine_endpoint(client, admin_headers, demo_project):
    response = client.get(f"{API}/mine", headers=admin_headers)
    assert response.status_code == 200
    assert any(item["id"] == demo_project["id"] for item in response.json())
