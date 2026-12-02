"""Role-based access control.

Permissions are grouped per resource with ``resource:action`` strings.
A role may hold a wildcard such as ``projects:*`` which covers every
action on that resource. The matrix mirrors ``lib/permissions.ts`` on the
frontend.
"""

from collections.abc import Callable

from fastapi import Depends

from app.core.authentication import get_current_user
from app.core.constants import Role
from app.core.exceptions import AuthorizationError
from app.models.user import User

FULL_ACCESS = {
    "users:*",
    "projects:*",
    "dashboard:*",
    "notifications:*",
    "analytics:*",
    "settings:*",
    "audit:read",
}

ROLE_PERMISSIONS: dict[str, set[str]] = {
    Role.ADMIN.value: FULL_ACCESS,
    Role.MANAGER.value: {
        "users:read",
        "projects:*",
        "dashboard:*",
        "notifications:*",
        "analytics:*",
        "settings:read",
    },
    Role.MEMBER.value: {
        "projects:read",
        "projects:write",
        "dashboard:read",
        "notifications:read",
        "analytics:read",
        "settings:read",
    },
    Role.VIEWER.value: {
        "projects:read",
        "dashboard:read",
        "notifications:read",
        "settings:read",
    },
}


def permissions_for_role(role: str) -> set[str]:
    return ROLE_PERMISSIONS.get(role, set())


def has_permission(role: str, permission: str) -> bool:
    """True when ``role`` grants ``permission`` (honouring wildcards)."""
    granted = permissions_for_role(role)
    if permission in granted:
        return True
    resource = permission.split(":", 1)[0]
    return f"{resource}:*" in granted


def has_any_permission(role: str, permissions: tuple[str, ...]) -> bool:
    return any(has_permission(role, permission) for permission in permissions)


def require_permissions(*required: str) -> Callable[..., User]:
    """Dependency factory: current user must hold at least one permission."""

    def dependency(user: User = Depends(get_current_user)) -> User:
        if not has_any_permission(user.role, required):
            raise AuthorizationError(
                f"Requires one of: {', '.join(required)}",
                details={"required": list(required), "role": user.role},
            )
        return user

    return dependency
