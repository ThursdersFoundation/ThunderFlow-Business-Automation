"""Project repository: domain queries, aggregations and member management."""

from datetime import date

from sqlalchemy import Date, func, or_
from sqlalchemy.orm import Session

from app.core.constants import ProjectStatus
from app.models.project import Project, project_members
from app.models.user import User
from app.repositories.base_repository import BaseRepository


class ProjectRepository(BaseRepository[Project]):
    def get_by_code(self, db: Session, code: str) -> Project | None:
        return db.query(Project).filter(func.upper(Project.code) == code.strip().upper()).first()

    def list_for_user(self, db: Session, user_id: int) -> list[Project]:
        """Projects owned by or with membership of ``user_id``."""
        return (
            db.query(Project)
            .outerjoin(project_members, project_members.c.project_id == Project.id)
            .filter(or_(Project.owner_id == user_id, project_members.c.user_id == user_id))
            .distinct()
            .order_by(Project.updated_at.desc())
            .all()
        )

    def search(self, db: Session, term: str) -> list[Project]:
        pattern = f"%{term.strip()}%"
        return (
            db.query(Project)
            .filter(Project.name.ilike(pattern) | Project.code.ilike(pattern))
            .order_by(Project.created_at.desc())
            .all()
        )

    def overdue(self, db: Session, *, today: date | None = None) -> list[Project]:
        today = today or date.today()
        return (
            db.query(Project)
            .filter(
                Project.due_date.isnot(None),
                Project.due_date < today,
                Project.status.in_([ProjectStatus.ACTIVE.value, ProjectStatus.PENDING_APPROVAL.value]),
            )
            .order_by(Project.due_date.asc())
            .all()
        )

    def due_within(self, db: Session, days: int, *, today: date | None = None) -> list[Project]:
        """Active projects due within ``days`` days (not yet overdue)."""
        today = today or date.today()
        horizon = date.fromordinal(today.toordinal() + days)
        return (
            db.query(Project)
            .filter(
                Project.due_date.isnot(None),
                Project.due_date >= today,
                Project.due_date <= horizon,
                Project.status == ProjectStatus.ACTIVE.value,
            )
            .order_by(Project.due_date.asc())
            .all()
        )

    # --- Aggregations --------------------------------------------------------

    def status_counts(self, db: Session) -> dict[str, int]:
        rows = db.query(Project.status, func.count(Project.id)).group_by(Project.status).all()
        return {status: int(count) for status, count in rows}

    def priority_counts(self, db: Session) -> dict[str, int]:
        rows = db.query(Project.priority, func.count(Project.id)).group_by(Project.priority).all()
        return {priority: int(count) for priority, count in rows}

    def avg_progress(self, db: Session) -> float:
        value = db.query(func.avg(Project.progress)).scalar()
        return round(float(value), 1) if value is not None else 0.0

    def monthly_series(self, db: Session, months: int = 6) -> list[dict]:
        """Python-side aggregation — portable across SQLite and PostgreSQL."""
        from datetime import datetime, timedelta

        projects = (
            db.query(Project.created_at, Project.completed_at)
            .filter(Project.created_at.isnot(None))
            .all()
        )
        now = datetime.utcnow()
        buckets: list[dict] = []
        for offset in range(months - 1, -1, -1):
            year, month = (now - timedelta(days=30 * offset)).timetuple()[:2]
            buckets.append({"label": f"{year:04d}-{month:02d}", "created": 0, "completed": 0})

        label_index = {bucket["label"]: i for i, bucket in enumerate(buckets)}
        for created_at, completed_at in projects:
            if created_at is not None:
                key = created_at.strftime("%Y-%m")
                if key in label_index:
                    buckets[label_index[key]]["created"] += 1
            if completed_at is not None:
                key = completed_at.strftime("%Y-%m")
                if key in label_index:
                    buckets[label_index[key]]["completed"] += 1
        return buckets

    # --- Members ---------------------------------------------------------------

    def add_member(self, db: Session, project: Project, user: User, role: str = "contributor") -> None:
        if user not in project.members:
            db.execute(
                project_members.insert().values(project_id=project.id, user_id=user.id, role=role)
            )
            db.commit()
            db.refresh(project)  # expire_on_commit=False → refresh the members collection

    def remove_member(self, db: Session, project: Project, user_id: int) -> bool:
        result = db.execute(
            project_members.delete().where(
                project_members.c.project_id == project.id,
                project_members.c.user_id == user_id,
            )
        )
        db.commit()
        db.refresh(project)
        return bool(result.rowcount)

    def top_owners(self, db: Session, limit: int = 5) -> list[tuple[User, int]]:
        rows = (
            db.query(User, func.count(Project.id))
            .join(Project, Project.owner_id == User.id)
            .group_by(User.id)
            .order_by(func.count(Project.id).desc())
            .limit(limit)
            .all()
        )
        return [(user, int(count)) for user, count in rows]


project_repository = ProjectRepository(Project)
