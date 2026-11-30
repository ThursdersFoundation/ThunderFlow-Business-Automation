"""Authentication endpoints: register, login, refresh, logout, me, password."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status

from app.api.v1.dependencies import DB, CurrentUser
from app.core.constants import AuditAction
from app.core.rate_limiter import rate_limit
from app.repositories.audit_repository import audit_repository
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
)
from app.schemas.common import Message
from app.schemas.user import UserOut
from app.services.auth_service import auth_service

router = APIRouter()


def _client_meta(request: Request) -> dict:
    return {
        "ip": request.client.host if request.client else None,
        "user_agent": request.headers.get("user-agent"),
    }


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(rate_limit(10, 60))], summary="Create a new account")
def register(payload: RegisterRequest, request: Request, db: DB) -> UserOut:
    meta = _client_meta(request)
    user = auth_service.register(db, payload, ip=meta["ip"])
    return UserOut.model_validate(user)


@router.post("/login", response_model=TokenResponse,
             dependencies=[Depends(rate_limit(10, 60))], summary="Exchange credentials for tokens")
def login(payload: LoginRequest, request: Request, db: DB) -> TokenResponse:
    meta = _client_meta(request)
    tokens, _user = auth_service.login(db, payload, ip=meta["ip"], user_agent=meta["user_agent"])
    return tokens


@router.post("/refresh", response_model=TokenResponse, summary="Rotate refresh token")
def refresh(payload: RefreshRequest, request: Request, db: DB) -> TokenResponse:
    meta = _client_meta(request)
    return auth_service.refresh(db, payload.refresh_token, ip=meta["ip"], user_agent=meta["user_agent"])


@router.post("/logout", response_model=Message, summary="Revoke a refresh token")
def logout(payload: RefreshRequest, db: DB) -> Message:
    revoked = auth_service.logout(db, payload.refresh_token)
    return Message(message="Logged out" if revoked else "Session already closed")


@router.get("/me", response_model=UserOut, summary="Current authenticated user")
def me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)


@router.post("/change-password", response_model=Message, summary="Change own password")
def change_password(payload: ChangePasswordRequest, user: CurrentUser, db: DB) -> Message:
    auth_service.change_password(
        db, user, current_password=payload.current_password, new_password=payload.new_password
    )
    return Message(message="Password updated — all sessions revoked, please log in again")
