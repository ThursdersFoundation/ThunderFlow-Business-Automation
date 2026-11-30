"""User management endpoints (admin)."""

from fastapi import APIRouter, status

from app.api.v1.dependencies import (
    DB,
    CurrentUser,
    Pagination,
    RequireUsersRead,
    RequireUsersWrite,
)
from app.schemas.common import Message, Paginated, paginate
from app.schemas.user import UserCreate, UserOut, UserUpdate
from app.services.user_service import user_service

router = APIRouter()


@router.get("", response_model=Paginated[UserOut], summary="List / search users")
def list_users(db: DB, page: Pagination, actor: RequireUsersRead,
               q: str | None = None) -> Paginated[UserOut]:
    users, total = user_service.list_users(db, page=page.page, size=page.size, search=q)
    return paginate([UserOut.model_validate(u) for u in users], page.page, page.size, total)


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED,
             summary="Create a user (admin)")
def create_user(payload: UserCreate, db: DB, actor: RequireUsersWrite) -> UserOut:
    user = user_service.create_user(db, payload, actor=actor)
    return UserOut.model_validate(user)


@router.get("/{user_id}", response_model=UserOut, summary="Get a user")
def get_user(user_id: int, db: DB, actor: RequireUsersRead) -> UserOut:
    return UserOut.model_validate(user_service.get_user(db, user_id))


@router.patch("/{user_id}", response_model=UserOut, summary="Update a user (admin)")
def update_user(user_id: int, payload: UserUpdate, db: DB, actor: RequireUsersWrite) -> UserOut:
    user = user_service.update_user(db, user_id, payload, actor=actor)
    return UserOut.model_validate(user)


@router.delete("/{user_id}", response_model=Message, summary="Deactivate a user (admin)")
def deactivate_user(user_id: int, db: DB, actor: RequireUsersWrite) -> Message:
    user_service.deactivate_user(db, user_id, actor=actor)
    return Message(message="User deactivated")
