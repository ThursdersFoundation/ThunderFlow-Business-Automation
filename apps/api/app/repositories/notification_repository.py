"""Notification repository."""

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.notification import Notification
from app.repositories.base_repository import BaseRepository


class NotificationRepository(BaseRepository[Notification]):
    def list_for_user(
        self,
        db: Session,
        user_id: int,
        *,
        unread_only: bool = False,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[Notification], int]:
        query = db.query(Notification).filter(Notification.user_id == user_id)
        if unread_only:
            query = query.filter(Notification.is_read.is_(False))
        total = query.count()
        items = (
            query.order_by(Notification.created_at.desc())
            .offset((page - 1) * size)
            .limit(size)
            .all()
        )
        return items, total

    def unread_count(self, db: Session, user_id: int) -> int:
        return int(
            db.query(func.count(Notification.id))
            .filter(Notification.user_id == user_id, Notification.is_read.is_(False))
            .scalar()
            or 0
        )

    def mark_read(self, db: Session, notification: Notification) -> None:
        from app.database.base import utcnow

        if not notification.is_read:
            notification.is_read = True
            notification.read_at = utcnow()
            db.commit()

    def mark_many_read(self, db: Session, user_id: int, ids: list[int]) -> int:
        """Mark the given notifications (belonging to ``user_id``) as read."""
        from app.database.base import utcnow

        notifications = (
            db.query(Notification)
            .filter(Notification.user_id == user_id, Notification.id.in_(ids), Notification.is_read.is_(False))
            .all()
        )
        now = utcnow()
        for notification in notifications:
            notification.is_read = True
            notification.read_at = now
        db.commit()
        return len(notifications)

    def mark_all_read(self, db: Session, user_id: int) -> int:
        from app.database.base import utcnow

        unread = (
            db.query(Notification)
            .filter(Notification.user_id == user_id, Notification.is_read.is_(False))
            .all()
        )
        now = utcnow()
        for notification in unread:
            notification.is_read = True
            notification.read_at = now
        db.commit()
        return len(unread)

    def create_bulk(self, db: Session, payloads: list[dict]) -> list[Notification]:
        notifications = [Notification(**payload) for payload in payloads]
        db.add_all(notifications)
        db.commit()
        return notifications


notification_repository = NotificationRepository(Notification)
