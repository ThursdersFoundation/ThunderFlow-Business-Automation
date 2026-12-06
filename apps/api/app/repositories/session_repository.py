"""Auth session repository: refresh-token lifecycle."""

from sqlalchemy.orm import Session

from app.models.session import AuthSession
from app.repositories.base_repository import BaseRepository


class SessionRepository(BaseRepository[AuthSession]):
    def get_by_token_hash(self, db: Session, token_hash: str) -> AuthSession | None:
        return db.query(AuthSession).filter(AuthSession.refresh_token_hash == token_hash).first()

    def get_valid(self, db: Session, token_hash: str) -> AuthSession | None:
        from datetime import datetime

        session = self.get_by_token_hash(db, token_hash)
        if session is None or session.is_revoked:
            return None
        if session.expires_at <= datetime.utcnow():
            return None
        return session

    def revoke(self, db: Session, session: AuthSession) -> None:
        from app.database.base import utcnow

        if not session.is_revoked:
            session.revoked_at = utcnow()
            db.commit()

    def revoke_all_for_user(self, db: Session, user_id: int) -> int:
        from app.database.base import utcnow

        active = (
            db.query(AuthSession)
            .filter(AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None))
            .all()
        )
        now = utcnow()
        for session in active:
            session.revoked_at = now
        db.commit()
        return len(active)

    def purge_expired(self, db: Session) -> int:
        """Delete sessions that expired more than a day ago (beat task)."""
        from datetime import datetime, timedelta

        cutoff = datetime.utcnow() - timedelta(days=1)
        stale = db.query(AuthSession).filter(AuthSession.expires_at < cutoff).all()
        for session in stale:
            db.delete(session)
        db.commit()
        return len(stale)


session_repository = SessionRepository(AuthSession)
