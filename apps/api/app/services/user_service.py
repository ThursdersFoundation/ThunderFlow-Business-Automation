"""User management service (admin-facing CRUD + self profile updates)."""

from app.core.constants import AuditAction, Role
from app.core.exceptions import AlreadyExistsError, NotFoundError, WorkflowError
from app.core.logging import get_logger
from app.core.permissions import permissions_for_role
from app.models.user import User
from app.repositories.audit_repository import audit_repository
from app.repositories.user_repository import user_repository
from app.core.security import hash_password

logger = get_logger(__name__)


class UserService:
    def list_users(self, db, *, page: int, size: int, search: str | None = None):
        if search:
            users = user_repository.search(db, search)
            total = len(users)
            start = (page - 1) * size
            return users[start : start + size], total
        return user_repository.get_multi(db, page=page, size=size, order_by="-created_at")

    def get_user(self, db, user_id: int) -> User:
        user = user_repository.get(db, user_id)
        if user is None:
            raise NotFoundError(f"User {user_id} not found")
        return user

    def create_user(self, db, data, *, actor: User, ip: str | None = None) -> User:
        if user_repository.get_by_email(db, data.email):
            raise AlreadyExistsError(f"An account with email {data.email} already exists")
        user = user_repository.create(
            db,
            {
                "email": data.email.lower().strip(),
                "hashed_password": hash_password(data.password),
                "full_name": data.full_name.strip(),
                "role": data.role.value if hasattr(data.role, "value") else data.role,
                "avatar_url": data.avatar_url,
            },
        )
        audit_repository.log(
            db,
            action=AuditAction.USER_CREATED.value,
            resource_type="user",
            resource_id=user.id,
            user_id=actor.id,
            ip_address=ip,
            detail={"email": user.email, "role": user.role},
        )
        return user

    def update_user(self, db, user_id: int, data, *, actor: User, ip: str | None = None) -> User:
        user = self.get_user(db, user_id)
        changes = data.model_dump(exclude_unset=True, exclude_none=True)
        if not changes:
            raise WorkflowError("No changes provided")

        # Guard: never leave the workspace without an active admin.
        demotes_admin = changes.get("role", Role.ADMIN.value) != Role.ADMIN.value
        deactivates_admin = changes.get("is_active") is False and user.role == Role.ADMIN.value
        if (demotes_admin or deactivates_admin) and user.role == Role.ADMIN.value:
            if user_repository.count_active_admins(db) <= 1:
                raise WorkflowError("Cannot demote or deactivate the last active admin")

        user = user_repository.update(db, db_obj=user, data=changes)
        audit_repository.log(
            db,
            action=AuditAction.USER_UPDATED.value,
            resource_type="user",
            resource_id=user.id,
            user_id=actor.id,
            ip_address=ip,
            detail={"changed": sorted(changes)},
        )
        return user

    def deactivate_user(self, db, user_id: int, *, actor: User, ip: str | None = None) -> User:
        user = self.get_user(db, user_id)
        if user.id == actor.id:
            raise WorkflowError("You cannot deactivate your own account")
        if user.role == Role.ADMIN.value and user_repository.count_active_admins(db) <= 1:
            raise WorkflowError("Cannot deactivate the last active admin")
        user = user_repository.update(db, db_obj=user, data={"is_active": False})
        audit_repository.log(
            db,
            action=AuditAction.USER_DEACTIVATED.value,
            resource_type="user",
            resource_id=user.id,
            user_id=actor.id,
            ip_address=ip,
        )
        return user

    def update_self(self, db, user: User, data) -> User:
        changes = data.model_dump(exclude_unset=True, exclude_none=True)
        return user_repository.update(db, db_obj=user, data=changes)

    def user_permissions(self, db, user_id: int) -> list[str]:
        user = self.get_user(db, user_id)
        return sorted(permissions_for_role(user.role))


user_service = UserService()
