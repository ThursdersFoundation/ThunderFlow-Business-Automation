"""User management endpoints — permission matrix and admin CRUD."""

API = "/api/v1/users"


def test_list_users_requires_authentication(client):
    assert client.get(API).status_code == 401


def test_member_cannot_list_users(client, member_headers):
    assert client.get(API, headers=member_headers).status_code == 403


def test_admin_lists_users_with_pagination(client, admin_headers):
    for index in range(7):
        client.post(
            "/api/v1/auth/register",
            json={"email": f"u{index}@bulk.test", "password": "BulkUser1", "full_name": f"User {index}"},
        )
    response = client.get(API, params={"page": 1, "size": 5}, headers=admin_headers)
    assert response.status_code == 200
    body = response.json()
    assert len(body["items"]) == 5
    assert body["meta"]["total"] >= 8
    assert body["meta"]["pages"] >= 2


def test_admin_searches_users(client, admin_headers):
    client.post(
        "/api/v1/auth/register",
        json={"email": "needle@search.test", "password": "SearchP1", "full_name": "Needle Haystack"},
    )
    response = client.get(API, params={"q": "needle"}, headers=admin_headers)
    assert response.status_code == 200
    emails = [user["email"] for user in response.json()["items"]]
    assert "needle@search.test" in emails


def test_admin_creates_user_with_role(client, admin_headers):
    response = client.post(
        API,
        json={"email": "made@by.admin", "password": "CreatedP1", "full_name": "Made Up", "role": "viewer"},
        headers=admin_headers,
    )
    assert response.status_code == 201
    assert response.json()["role"] == "viewer"


def test_admin_updates_user_role(client, admin_headers):
    created = client.post(
        API,
        json={"email": "promote@me.test", "password": "PromoteP1", "full_name": "Promo"},
        headers=admin_headers,
    ).json()
    updated = client.patch(
        f"{API}/{created['id']}", json={"role": "manager"}, headers=admin_headers
    )
    assert updated.status_code == 200
    assert updated.json()["role"] == "manager"


def test_admin_cannot_demote_last_active_admin(client, admin, admin_headers):
    response = client.patch(f"{API}/{admin.id}", json={"role": "member"}, headers=admin_headers)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "WORKFLOW_VIOLATION"


def test_admin_cannot_deactivate_self(client, admin, admin_headers):
    response = client.delete(f"{API}/{admin.id}", headers=admin_headers)
    assert response.status_code == 400


def test_deactivate_user_blocks_login(client, admin_headers):
    created = client.post(
        API,
        json={"email": "ghost@user.test", "password": "GhostPass1", "full_name": "Ghost"},
        headers=admin_headers,
    ).json()
    assert client.delete(f"{API}/{created['id']}", headers=admin_headers).status_code == 200
    login = client.post(
        "/api/v1/auth/login", json={"email": "ghost@user.test", "password": "GhostPass1"}
    )
    assert login.status_code == 401


def test_get_unknown_user_404(client, admin_headers):
    assert client.get(f"{API}/9999", headers=admin_headers).status_code == 404
