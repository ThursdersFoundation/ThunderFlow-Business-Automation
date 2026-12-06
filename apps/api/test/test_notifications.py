"""Notification endpoints: listing, read state, announcements."""

NOTIFICATIONS = "/api/v1/notifications"


def test_project_events_create_notifications(client, member_headers, db_session):
    # creating a project notifies the owner (workflow) and automation rule
    client.post("/api/v1/projects", json={"name": "Notify Me"}, headers=member_headers)
    response = client.get(NOTIFICATIONS, headers=member_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["meta"]["total"] >= 2  # welcome + created + automation info
    types = {item["type"] for item in body["items"]}
    assert "success" in types or "project" in types


def test_unread_count_and_read_all(client, member_headers):
    before = client.get(f"{NOTIFICATIONS}/unread-count", headers=member_headers).json()["count"]
    assert before >= 1

    marked = client.post(f"{NOTIFICATIONS}/read-all", headers=member_headers)
    assert marked.status_code == 200

    after = client.get(f"{NOTIFICATIONS}/unread-count", headers=member_headers).json()["count"]
    assert after == 0


def test_mark_single_notification_read(client, member_headers):
    listed = client.get(NOTIFICATIONS, headers=member_headers).json()
    target = listed["items"][0]
    assert target["is_read"] is False

    updated = client.patch(
        f"{NOTIFICATIONS}/{target['id']}", json={"is_read": True}, headers=member_headers
    )
    assert updated.status_code == 200
    assert updated.json()["is_read"] is True
    assert updated.json()["read_at"] is not None


def test_bulk_read(client, member_headers):
    listed = client.get(NOTIFICATIONS, headers=member_headers).json()
    ids = [item["id"] for item in listed["items"][:2]]
    response = client.post(f"{NOTIFICATIONS}/read-bulk", json={"ids": ids}, headers=member_headers)
    assert response.status_code == 200
    assert "2" in response.json()["message"] or "Marked" in response.json()["message"]


def test_cannot_read_others_notification(client, member_headers, admin_headers, admin):
    listed = client.get(NOTIFICATIONS, headers=admin_headers).json()
    if not listed["items"]:
        return
    foreign_id = listed["items"][0]["id"]
    response = client.get(f"{NOTIFICATIONS}/{foreign_id}", headers=member_headers)
    assert response.status_code == 404


def test_announcement_fans_out(client, admin_headers, member_headers):
    sent = client.post(
        f"{NOTIFICATIONS}/announcements",
        json={"title": "Platform update", "message": "ThunderFlow 1.0 shipped."},
        headers=admin_headers,
    )
    assert sent.status_code == 201
    assert "1" in sent.json()["message"]  # at least the member received it

    member_list = client.get(NOTIFICATIONS, headers=member_headers).json()
    assert any(item["title"] == "Platform update" for item in member_list["items"])


def test_member_cannot_send_announcements(client, member_headers):
    response = client.post(
        f"{NOTIFICATIONS}/announcements",
        json={"title": "Nope", "message": "Members cannot broadcast"},
        headers=member_headers,
    )
    assert response.status_code == 403
