"""Audit log repository."""

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog
from app.models.user import User
from app.repositories.base_repository import BaseRepository


class AuditRepository(BaseRepository[AuditLog]):
    def log(
        self,
        db: Session,
        *,
        action: str,
        resource_type: str,
        resource_id: str | int | None = None,
        user_id: int | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
        detail: dict | None = None,
    ) -> AuditLog:
        entry = AuditLog(
            action=action,
            resource_type=resource_type,
            resource_id=str(resource_id) if resource_id is not None else None,
            user_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            detail=detail,
        )
        db.add(entry)
        db.commit()
        return entry

    def list_recent(
        self,
        db: Session,
        *,
        limit: int = 20,
        resource_type: str | None = None,
        user_id: int | None = None,
    ) -> list[tuple[AuditLog, str | None]]:
        """Recent entries joined with the acting user's name."""
        query = db.query(AuditLog, User.full_name).outerjoin(User, AuditLog.user_id == User.id)
        if resource_type:
            query = query.filter(AuditLog.resource_type == resource_type)
        if user_id is not None:
            query = query.filter(AuditLog.user_id == user_id)
        return (
            query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
            .limit(limit)
            .all()
        )

    def count_for_resource(self, db: Session, resource_type: str, resource_id: str | int) -> int:
        return int(
            db.query(func.count(AuditLog.id))
            .filter(
                AuditLog.resource_type == resource_type,
                AuditLog.resource_id == str(resource_id),
            )
            .scalar()
            or 0
        )

    def timeline_for_resource(
        self, db: Session, resource_type: str, resource_id: str | int, limit: int = 50
    ) -> list[tuple[AuditLog, str | None]]:
        return (
            db.query(AuditLog, User.full_name)
            .outerjoin(User, AuditLog.user_id == User.id)
            .filter(
                AuditLog.resource_type == resource_type,
                AuditLog.resource_id == str(resource_id),
            )
            .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
            .limit(limit)
            .all()
        )


audit_repository = AuditRepository(AuditLog)
