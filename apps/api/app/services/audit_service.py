"""Audit service — thin orchestration over the audit repository."""

from app.models.user import User
from app.repositories.audit_repository import audit_repository


class AuditService:
    def record(self, db, *, actor: User, action: str, resource_type: str,
               resource_id: str | int | None = None, ip: str | None = None,
               user_agent: str | None = None, detail: dict | None = None):
        return audit_repository.log(
            db,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            user_id=actor.id,
            ip_address=ip,
            user_agent=user_agent,
            detail=detail,
        )

    def recent(self, db, *, limit: int = 20, resource_type: str | None = None,
               user_id: int | None = None) -> list[dict]:
        entries = audit_repository.list_recent(
            db, limit=limit, resource_type=resource_type, user_id=user_id
        )
        return [
            {
                "id": entry.id,
                "action": entry.action,
                "resource_type": entry.resource_type,
                "resource_id": entry.resource_id,
                "user_id": entry.user_id,
                "user_name": user_name,
                "detail": entry.detail,
                "created_at": entry.created_at,
            }
            for entry, user_name in entries
        ]


audit_service = AuditService()
