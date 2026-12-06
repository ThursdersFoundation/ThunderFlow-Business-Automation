"""Report workflow — structured report builders used by the report worker."""

from datetime import date

from sqlalchemy.orm import Session

from app.core.constants import ProjectStatus
from app.core.exceptions import NotFoundError
from app.repositories.audit_repository import audit_repository
from app.repositories.project_repository import project_repository
from app.services.analytics_service import analytics_service


def build_project_report(db: Session, project_id: int) -> dict:
    """Full single-project report: facts, team, timeline and health flags."""
    project = project_repository.get(db, project_id)
    if project is None:
        raise NotFoundError(f"Project {project_id} not found")

    timeline = audit_repository.timeline_for_resource(db, "project", project.id, limit=25)
    return {
        "project": {
            "id": project.id,
            "name": project.name,
            "code": project.code,
            "status": project.status,
            "priority": project.priority,
            "progress": project.progress,
            "budget": float(project.budget) if project.budget is not None else None,
            "start_date": project.start_date.isoformat() if project.start_date else None,
            "due_date": project.due_date.isoformat() if project.due_date else None,
            "completed_at": project.completed_at.isoformat() if project.completed_at else None,
            "is_overdue": project.is_overdue,
        },
        "team": {
            "owner": project.owner.full_name if project.owner else None,
            "members": [member.full_name for member in project.members],
            "member_count": len(project.members),
        },
        "timeline": [
            {
                "action": entry.action,
                "actor": user_name,
                "detail": entry.detail,
                "created_at": entry.created_at.isoformat(),
            }
            for entry, user_name in reversed(timeline)
        ],
        "generated_at": date.today().isoformat(),
    }


def build_executive_summary(db: Session) -> dict:
    """Workspace-wide snapshot for executives / the daily digest email."""
    analytics = analytics_service.project_analytics(db)
    overdue = project_repository.overdue(db)
    at_risk = project_repository.due_within(db, days=7)

    return {
        "totals": {
            "projects": analytics["total_projects"],
            "active": analytics["by_status"].get(ProjectStatus.ACTIVE.value, 0),
            "completed": analytics["by_status"].get(ProjectStatus.COMPLETED.value, 0),
        },
        "completion_rate": analytics["completion_rate"],
        "avg_progress": analytics["avg_progress"],
        "overdue": [
            {"code": p.code, "name": p.name, "due_date": p.due_date.isoformat() if p.due_date else None}
            for p in overdue
        ],
        "due_this_week": [
            {"code": p.code, "name": p.name, "due_date": p.due_date.isoformat() if p.due_date else None}
            for p in at_risk
        ],
    }
