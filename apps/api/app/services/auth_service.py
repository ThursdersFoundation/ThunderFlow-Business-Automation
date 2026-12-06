"""JWT authentication service: register, login, refresh rotation, logout."""

from app.core.config import settings
from app.core.constants import AuditAction, Role
from app.core.exceptions import AlreadyExistsError, AuthenticationError, WorkflowError
from app.core.logging import get_logger
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.models.user import User
from app.repositories.audit_repository import audit_repository
from app.repositories.session_repository import session_repository
from app.repositories.user_repository import user_repository
from app.schemas.auth import RegisterRequest
from app.schemas.auth import TokenResponse
from app.workflows import user_workflow

logger = get_logger(__name__)


class AuthService:
    # --- Registration ---------------------------------------------------------

    def register(self, db, data: RegisterRequest, *, ip: str | None = None) -> User:
        if user_repository.get_by_email(db, data.email):
            raise AlreadyExistsError(f"An account with email {data.email} already exists")
        user = user_repository.create(
            db,
            {
                "email": data.email.lower().strip(),
                "hashed_password": hash_password(data.password),
                "full_name": data.full_name.strip(),
                "role": Role.MEMBER.value,
            },
        )
        audit_repository.log(
            db,
            action=AuditAction.USER_REGISTERED.value,
            resource_type="user",
            resource_id=user.id,
            user_id=user.id,
            ip_address=ip,
            detail={"email": user.email},
        )
        user_workflow.onboarding(db, user)
        logger.info("New user registered: %s", user.email)
        return user

    # --- Login ------------------------------------------------------------------

    def authenticate(self, db, email: str, password: str) -> User:
        user = user_repository.get_by_email(db, email)
        if user is None or not verify_password(password, user.hashed_password):
            raise AuthenticationError("Invalid email or password")
        if not user.is_active:
            raise AuthenticationError("Account is deactivated")
        return user

    def login(self, db, data, *, ip: str | None = None, user_agent: str | None = None) -> tuple[TokenResponse, User]:
        user = self.authenticate(db, data.email, data.password)
        tokens = self._issue_tokens(db, user, ip=ip, user_agent=user_agent)
        user_repository.update_last_login(db, user)
        audit_repository.log(
            db,
            action=AuditAction.USER_LOGIN.value,
            resource_type="user",
            resource_id=user.id,
            user_id=user.id,
            ip_address=ip,
        )
        logger.info("User logged in: %s", user.email)
        return tokens, user

    def refresh(self, db, refresh_token: str, *, ip: str | None = None, user_agent: str | None = None) -> TokenResponse:
        """Rotate the refresh token: old session revoked, a new pair issued."""
        payload = decode_token(refresh_token, expected_type="refresh")
        token_hash = hash_token(refresh_token)
        session = session_repository.get_valid(db, token_hash)
        if session is None:
            raise AuthenticationError("Refresh token is no longer valid")

        user = user_repository.get(db, session.user_id)
        if user is None or not user.is_active:
            raise AuthenticationError("Account is no longer active")

        session_repository.revoke(db, session)
        tokens = self._issue_tokens(db, user, ip=ip, user_agent=user_agent)
        return tokens

    def logout(self, db, refresh_token: str) -> bool:
        session = session_repository.get_by_token_hash(db, hash_token(refresh_token))
        if session is None:
            return False
        session_repository.revoke(db, session)
        audit_repository.log(
            db,
            action=AuditAction.USER_LOGOUT.value,
            resource_type="user",
            resource_id=session.user_id,
            user_id=session.user_id,
        )
        return True

    def change_password(self, db, user: User, *, current_password: str, new_password: str) -> None:
        if not verify_password(current_password, user.hashed_password):
            raise AuthenticationError("Current password is incorrect")
        if verify_password(new_password, user.hashed_password):
            raise WorkflowError("New password must be different from the current one")
        user.hashed_password = hash_password(new_password)
        db.commit()
        session_repository.revoke_all_for_user(db, user.id)
        audit_repository.log(
            db,
            action=AuditAction.PASSWORD_CHANGED.value,
            resource_type="user",
            resource_id=user.id,
            user_id=user.id,
        )

    # --- Internals -----------------------------------------------------------------

    def _issue_tokens(self, db, user: User, *, ip: str | None, user_agent: str | None) -> TokenResponse:
        access_token = create_access_token(user.id, user.role)
        refresh_token, _jti = create_refresh_token(user.id)
        from datetime import datetime, timedelta

        session_repository.create(
            db,
            {
                "user_id": user.id,
                "refresh_token_hash": hash_token(refresh_token),
                "ip_address": ip,
                "user_agent": (user_agent or "")[:255],
                "expires_at": datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
            },
        )
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )


auth_service = AuthService()
