"""User repository."""

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.constants import Role
from app.models.user import User
from app.repositories.base_repository import BaseRepository


class UserRepository(BaseRepository[User]):
    def get_by_email(self, db: Session, email: str) -> User | None:
        return db.query(User).filter(func.lower(User.email) == email.strip().lower()).first()

    def list_active(self, db: Session) -> list[User]:
        return db.query(User).filter(User.is_active.is_(True)).order_by(User.full_name).all()

    def search(self, db: Session, term: str) -> list[User]:
        pattern = f"%{term.strip()}%"
        return (
            db.query(User)
            .filter(User.email.ilike(pattern) | User.full_name.ilike(pattern))
            .order_by(User.created_at.desc())
            .all()
        )

    def count_by_role(self, db: Session) -> dict[str, int]:
        rows = db.query(User.role, func.count(User.id)).group_by(User.role).all()
        return {role: int(count) for role, count in rows}

    def count_active_admins(self, db: Session) -> int:
        return int(
            db.query(func.count(User.id))
            .filter(User.role == Role.ADMIN.value, User.is_active.is_(True))
            .scalar()
            or 0
        )

    def count_new_since(self, db: Session, since) -> int:
        return int(
            db.query(func.count(User.id)).filter(User.created_at >= since).scalar() or 0
        )

    def update_last_login(self, db: Session, user: User) -> None:
        from app.database.base import utcnow

        user.last_login_at = utcnow()
        db.commit()


user_repository = UserRepository(User)
