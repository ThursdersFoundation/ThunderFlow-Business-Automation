"""Authentication flows: register, login, refresh rotation, logout, password change."""

API = "/api/v1/auth"

ADMIN_EMAIL = "admin@test.thunderflow"
ADMIN_PASSWORD = "AdminPassw0rd"


def test_register_creates_member_account(client):
    response = client.post(
        f"{API}/register",
        json={"email": "new@test.thunderflow", "password": "Strong1Pass", "full_name": "New User"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "new@test.thunderflow"
    assert body["role"] == "member"
    assert body["is_active"] is True
    assert "hashed_password" not in body


def test_register_rejects_duplicate_email(client):
    payload = {"email": "dup@test.thunderflow", "password": "Strong1Pass", "full_name": "Dup"}
    assert client.post(f"{API}/register", json=payload).status_code == 201
    duplicate = client.post(f"{API}/register", json=payload)
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "ALREADY_EXISTS"


def test_register_rejects_weak_password(client):
    response = client.post(
        f"{API}/register",
        json={"email": "weak@test.thunderflow", "password": "allletters", "full_name": "Weak"},
    )
    assert response.status_code == 422


def test_register_sends_welcome_notification(client, db_session):
    from app.models.user import User
    from app.repositories.notification_repository import notification_repository

    client.post(
        f"{API}/register",
        json={"email": "welcome@test.thunderflow", "password": "Strong1Pass", "full_name": "W"},
    )
    user = db_session.query(User).filter_by(email="welcome@test.thunderflow").first()
    assert user is not None
    unread = notification_repository.unread_count(db_session, user.id)
    assert unread >= 1


def test_login_returns_token_pair(client, admin):
    response = client.post(f"{API}/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] > 0
    assert len(body["access_token"]) > 20
    assert len(body["refresh_token"]) > 20


def test_login_rejects_bad_credentials(client, admin):
    response = client.post(f"{API}/login", json={"email": ADMIN_EMAIL, "password": "wrong-pass"})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTHENTICATION_FAILED"


def test_me_requires_token(client):
    assert client.get(f"{API}/me").status_code == 401


def test_me_returns_current_user(client, admin_headers):
    response = client.get(f"{API}/me", headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["email"] == ADMIN_EMAIL


def test_refresh_rotates_tokens(client, admin):
    login = client.post(f"{API}/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}).json()

    first_rotation = client.post(f"{API}/refresh", json={"refresh_token": login["refresh_token"]})
    assert first_rotation.status_code == 200
    new_tokens = first_rotation.json()

    # The old refresh token must be revoked after rotation.
    replay = client.post(f"{API}/refresh", json={"refresh_token": login["refresh_token"]})
    assert replay.status_code == 401

    # The new refresh token is valid.
    second_rotation = client.post(f"{API}/refresh", json={"refresh_token": new_tokens["refresh_token"]})
    assert second_rotation.status_code == 200


def test_refresh_rejects_access_token(client, admin_headers):
    access = admin_headers["Authorization"].removeprefix("Bearer ")
    response = client.post(f"{API}/refresh", json={"refresh_token": access})
    assert response.status_code == 401


def test_logout_revokes_refresh_token(client, admin):
    login = client.post(f"{API}/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}).json()
    logout = client.post(f"{API}/logout", json={"refresh_token": login["refresh_token"]})
    assert logout.status_code == 200
    replay = client.post(f"{API}/refresh", json={"refresh_token": login["refresh_token"]})
    assert replay.status_code == 401


def test_change_password_revokes_sessions(client, admin):
    login = client.post(f"{API}/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}).json()
    changed = client.post(
        f"{API}/change-password",
        json={"current_password": ADMIN_PASSWORD, "new_password": "FreshPass123"},
        headers={"Authorization": f"Bearer {login['access_token']}"},
    )
    assert changed.status_code == 200

    replay = client.post(f"{API}/refresh", json={"refresh_token": login["refresh_token"]})
    assert replay.status_code == 401

    relogin = client.post(f"{API}/login", json={"email": ADMIN_EMAIL, "password": "FreshPass123"})
    assert relogin.status_code == 200
