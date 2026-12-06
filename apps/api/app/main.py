"""ThunderFlow API entry point.

Run with: ``uvicorn app.main:app --reload``
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.database.base import Base
from app.database.connection import SessionLocal, engine
from app.middleware.cors import setup_cors
from app.middleware.error_handler import setup_error_handling
from app.middleware.logging import RequestLoggingMiddleware
from app.middleware.request_id import RequestIDMiddleware
from app.middleware.security_headers import SecurityHeadersMiddleware

logger = get_logger("thunderflow.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: optionally create tables and seed demo data."""
    configure_logging(settings.LOG_LEVEL)
    if settings.AUTO_CREATE_TABLES:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables ensured")
    if settings.SEED_ON_START:
        from app.database.seed import seed_database

        with SessionLocal() as db:
            created = seed_database(db)
        logger.info("Seed data %s", "created" if created else "already present")
    yield
    engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "Business automation platform API — projects, approvals, dashboards, "
            "notifications, analytics and background automation."
        ),
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # Middleware — the last-added runs first (outermost).
    setup_cors(app)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(RequestIDMiddleware)

    setup_error_handling(app)
    app.include_router(api_router, prefix=settings.API_V1_PREFIX)

    @app.get("/", include_in_schema=False)
    def root() -> dict:
        return {
            "service": "ThunderFlow Business Automation API",
            "version": settings.APP_VERSION,
            "docs": "/docs",
            "health": f"{settings.API_V1_PREFIX}/health",
        }

    return app


app = create_app()
