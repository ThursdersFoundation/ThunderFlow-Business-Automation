"""Shared FastAPI dependencies for the v1 routers."""

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Query

from app.core.constants import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE
from app.core.permissions import require_permissions
from app.database.session import get_db
from app.models.user import User

from sqlalchemy.orm import Session


@dataclass
class PageParams:
    page: int
    size: int

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.size


def pagination_params(
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE)] = DEFAULT_PAGE_SIZE,
) -> PageParams:
    return PageParams(page=page, size=size)


# Convenience annotations used across routers.
DB = Annotated[Session, Depends(get_db)]


def get_current_user_active(user: Annotated[User, Depends(require_permissions("dashboard:read"))]) -> User:
    """Any authenticated user with the baseline ``dashboard:read`` permission."""
    return user


CurrentUser = Annotated[User, Depends(get_current_user_active)]


Pagination = Annotated[PageParams, Depends(pagination_params)]
RequireProjectsRead = Annotated[User, Depends(require_permissions("projects:read"))]
RequireProjectsWrite = Annotated[User, Depends(require_permissions("projects:write"))]
RequireProjectsApprove = Annotated[User, Depends(require_permissions("projects:approve"))]
RequireUsersRead = Annotated[User, Depends(require_permissions("users:read"))]
RequireUsersWrite = Annotated[User, Depends(require_permissions("users:write"))]
RequireNotificationsManage = Annotated[User, Depends(require_permissions("notifications:write"))]
RequireAnalyticsRead = Annotated[User, Depends(require_permissions("analytics:read"))]
RequireSettingsWrite = Annotated[User, Depends(require_permissions("settings:write"))]
