"""Notification endpoints."""

from fastapi import APIRouter, Query, status

from app.api.v1.dependencies import DB, CurrentUser, Pagination, RequireNotificationsManage
from app.schemas.common import Message, Paginated, paginate
from app.schemas.notification import (
    AnnouncementRequest,
    BulkReadRequest,
    NotificationOut,
    NotificationUpdate,
)
from app.services.notification_service import notification_service

router = APIRouter()


@router.get("", response_model=Paginated[NotificationOut], summary="My notifications")
def list_notifications(db: DB, page: Pagination, user: CurrentUser,
                       unread: bool = False) -> Paginated[NotificationOut]:
    items, total = notification_service.list_for_user(
        db, user, unread_only=unread, page=page.page, size=page.size
    )
    return paginate([NotificationOut.model_validate(n) for n in items], page.page, page.size, total)


@router.get("/unread-count", summary="Unread notification count")
def unread_count(db: DB, user: CurrentUser) -> dict:
    return {"count": notification_service.unread_count(db, user)}


@router.post("/read-all", response_model=Message, summary="Mark all my notifications read")
def read_all(db: DB, user: CurrentUser) -> Message:
    marked = notification_service.mark_all_read(db, user)
    return Message(message=f"Marked {marked} notification(s) as read")


@router.post("/read-bulk", response_model=Message, summary="Mark selected notifications read")
def read_bulk(payload: BulkReadRequest, db: DB, user: CurrentUser) -> Message:
    marked = notification_service.mark_many_read(db, user, payload.ids)
    return Message(message=f"Marked {marked} notification(s) as read")


@router.post("/announcements", response_model=Message, status_code=status.HTTP_201_CREATED,
             summary="Broadcast an announcement to all active users (manager/admin)")
def announce(payload: AnnouncementRequest, db: DB, actor: RequireNotificationsManage) -> Message:
    recipients = notification_service.send_announcement(
        db, actor=actor, title=payload.title, message=payload.message,
        type_=payload.type.value,
    )
    return Message(message=f"Announcement sent to {recipients} user(s)")


@router.get("/{notification_id}", response_model=NotificationOut, summary="Get one of my notifications")
def get_notification(notification_id: int, db: DB, user: CurrentUser) -> NotificationOut:
    return NotificationOut.model_validate(
        notification_service.get_own_notification(db, user, notification_id)
    )


@router.patch("/{notification_id}", response_model=NotificationOut, summary="Mark a notification read/unread")
def update_notification(notification_id: int, payload: NotificationUpdate, db: DB,
                        user: CurrentUser) -> NotificationOut:
    notification = notification_service.mark_read(db, user, notification_id, payload.is_read)
    return NotificationOut.model_validate(notification)
