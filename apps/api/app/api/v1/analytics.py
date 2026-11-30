"""Analytics endpoints."""

from fastapi import APIRouter, Query

from app.api.v1.dependencies import DB, RequireAnalyticsRead
from app.schemas.analytics import ProjectAnalytics, UserAnalytics
from app.services.analytics_service import analytics_service

router = APIRouter()


@router.get("/projects", response_model=ProjectAnalytics, summary="Project analytics")
def project_analytics(db: DB, actor: RequireAnalyticsRead,
                      period_days: int = Query(default=90, ge=7, le=365)) -> ProjectAnalytics:
    return ProjectAnalytics(**analytics_service.project_analytics(db, period_days=period_days))


@router.get("/users", response_model=UserAnalytics, summary="User analytics")
def user_analytics(db: DB, actor: RequireAnalyticsRead) -> UserAnalytics:
    return UserAnalytics(**analytics_service.user_analytics(db))
