"""Health check endpoints."""

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.database.connection import ping

router = APIRouter()


@router.get("/health", summary="Liveness probe")
def health() -> dict:
    return {
        "status": "ok",
        "service": "thunderflow-api",
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
    }


@router.get("/health/ready", summary="Readiness probe (database connectivity)")
def readiness() -> JSONResponse:
    if ping():
        return JSONResponse(content={"status": "ready", "database": "up"})
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"status": "degraded", "database": "down"},
    )
