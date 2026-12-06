"""Notification service: user-facing reads/updates + admin announcements."""

from app.core.constants import AuditAction
from app.core.exceptions import NotFoundError
from app.models.notification import Notification
from app.models.user import User
from app.repositories.audit_repository import audit_repository
from app.repositories.notification_repository import notification_repository
from app.repositories.user_repository import user_repository


class NotificationService:
    def list_for_user(self, db, user: User, *, unread_only: bool = False,
                      page: int = 1, size: int = 20) -> tuple[list[Notification], int]:
        return notification_repository.list_for_user(
            db, user.id, unread_only=unread_only, page=page, size=size
        )

    def unread_count(self, db, user: User) -> int:
        return notification_repository.unread_count(db, user.id)

    def get_own_notification(self, db, user: User, notification_id: int) -> Notification:
        notification = notification_repository.get(db, notification_id)
        if notification is None or notification.user_id != user.id:
            raise NotFoundError(f"Notification {notification_id} not found")
        return notification

    def mark_read(self, db, user: User, notification_id: int, is_read: bool = True) -> Notification:
        notification = self.get_own_notification(db, user, notification_id)
        if is_read:
            notification_repository.mark_read(db, notification)
        return notification

    def mark_many_read(self, db, user: User, ids: list[int]) -> int:
        return notification_repository.mark_many_read(db, user.id, ids)

    def mark_all_read(self, db, user: User) -> int:
        return notification_repository.mark_all_read(db, user.id)

    def send_announcement(self, db, *, actor: User, title: str, message: str,
                          type_: str, ip: str | None = None) -> int:
        """Fan out an admin announcement to every active user."""
        recipients = [u for u in user_repository.list_active(db) if u.id != actor.id]
        payloads = [
            {
                "user_id": recipient.id,
                "type": type_,
                "title": title,
                "message": message,
            }
            for recipient in recipients
        ]
        notification_repository.create_bulk(db, payloads)
        audit_repository.log(
            db,
            action=AuditAction.ANNOUNCEMENT_SENT.value,
            resource_type="announcement",
            user_id=actor.id,
            ip_address=ip,
            detail={"title": title, "recipients": len(recipients)},
        )
        return len(recipients)


notification_service = NotificationService()
