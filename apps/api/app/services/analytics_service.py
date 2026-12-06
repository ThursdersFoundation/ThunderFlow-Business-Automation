"""Analytics service: project and user aggregates, all computed portably."""

from datetime import timedelta

from app.database.base import utcnow
from app.models.user import User
from app.repositories.audit_repository import audit_repository
from app.repositories.project_repository import project_repository
from app.repositories.user_repository import user_repository
from app.core.constants import ProjectStatus

DEFAULT_PERIOD_DAYS = 90


class AnalyticsService:
    def project_analytics(self, db, *, period_days: int = DEFAULT_PERIOD_DAYS) -> dict:
        total = project_repository.count(db)
        by_status = project_repository.status_counts(db)
        completed = by_status.get(ProjectStatus.COMPLETED.value, 0)
        overdue = len(project_repository.overdue(db))

        return {
            "period_days": period_days,
            "total_projects": total,
            "completion_rate": round(completed / total * 100, 1) if total else 0.0,
            "avg_progress": project_repository.avg_progress(db),
            "overdue_projects": overdue,
            "by_status": by_status,
            "by_priority": project_repository.priority_counts(db),
            "monthly": project_repository.monthly_series(db, months=6),
        }

    def user_analytics(self, db) -> dict:
        total_users = user_repository.count(db)
        active_users = user_repository.count(db, is_active=True)
        new_users = user_repository.count_new_since(db, utcnow() - timedelta(days=30))
        top_owners = project_repository.top_owners(db, limit=5)

        return {
            "total_users": total_users,
            "active_users": active_users,
            "new_users_last_30d": new_users,
            "by_role": user_repository.count_by_role(db),
            "top_project_owners": [
                {"user_id": owner.id, "name": owner.full_name, "project_count": count}
                for owner, count in top_owners
            ],
        }

    def project_health_events(self, db, *, limit: int = 50) -> list[dict]:
        entries = audit_repository.list_recent(
            db, limit=limit, resource_type="project"
        )
        return [
            {
                "id": entry.id,
                "action": entry.action,
                "resource_id": entry.resource_id,
                "user_name": user_name,
                "created_at": entry.created_at,
            }
            for entry, user_name in entries
        ]


analytics_service = AnalyticsService()
