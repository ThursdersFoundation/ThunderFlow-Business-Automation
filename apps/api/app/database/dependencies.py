"""Shared database dependencies (re-exported for router convenience)."""

from app.core.authentication import get_current_user
from app.database.session import get_db

__all__ = ["get_db", "get_current_user"]
