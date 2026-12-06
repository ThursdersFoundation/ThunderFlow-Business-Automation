"""Dashboard service: aggregated counters, recent projects and activity feed."""

from app.models.user import User
from app.repositories.audit_repository import audit_repository
from app.repositories.notification_repository import notification_repository
from app.repositories.project_repository import project_repository
from app.repositories.user_repository import user_repository
from app.core.constants import ProjectStatus

ACTIVITY_LIMIT = 10
UPCOMING_DAYS = 14


class DashboardService:
    def summary(self, db, user: User) -> dict:
        projects = project_repository.list_for_user(db, user.id)
        my_project_ids = {p.id for p in projects}

        total_projects = project_repository.count(db)
        by_status = project_repository.status_counts(db)
        active = by_status.get(ProjectStatus.ACTIVE.value, 0)
        completed = by_status.get(ProjectStatus.COMPLETED.value, 0)
        overdue = len(project_repository.overdue(db))

        recent, _total = project_repository.get_multi(db, page=1, size=5, order_by="-created_at")
        upcoming = project_repository.due_within(db, UPCOMING_DAYS)[:5]

        return {
            "total_projects": total_projects,
            "active_projects": active,
            "completed_projects": completed,
            "overdue_projects": overdue,
            "my_projects": len(my_project_ids),
            "total_users": user_repository.count(db),
            "unread_notifications": notification_repository.unread_count(db, user.id),
            "by_status": by_status,
            "recent_projects": recent,
            "upcoming_deadlines": upcoming,
        }

    def activity(self, db, *, limit: int = ACTIVITY_LIMIT) -> list[dict]:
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
            for entry, user_name in audit_repository.list_recent(db, limit=limit)
        ]


dashboard_service = DashboardService()
