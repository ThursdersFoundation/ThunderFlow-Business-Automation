"""Dashboard endpoints."""

from fastapi import APIRouter, Query

from app.api.v1.dependencies import DB, CurrentUser
from app.schemas.dashboard import ActivityItem, DashboardSummary
from app.services.dashboard_service import dashboard_service

router = APIRouter()


@router.get("/summary", response_model=DashboardSummary, summary="Aggregated dashboard counters")
def summary(db: DB, user: CurrentUser) -> DashboardSummary:
    return DashboardSummary(**dashboard_service.summary(db, user))


@router.get("/activity", response_model=list[ActivityItem], summary="Recent workspace activity")
def activity(db: DB, user: CurrentUser,
             limit: int = Query(default=10, ge=1, le=100)) -> list[ActivityItem]:
    return [ActivityItem(**item) for item in dashboard_service.activity(db, limit=limit)]
