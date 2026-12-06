"""Project model plus the ``project_members`` association table."""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Column, Date, DateTime, ForeignKey, Integer, Numeric, String, Table, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import ProjectPriority, ProjectStatus
from app.database.base import Base, TimestampMixin

project_members = Table(
    "project_members",
    Base.metadata,
    Column("project_id", ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True),
    Column("user_id", ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("role", String(50), default="contributor", nullable=False),
)


class Project(TimestampMixin, Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    code: Mapped[str] = mapped_column(String(30), unique=True, index=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, default=None)
    status: Mapped[str] = mapped_column(
        String(30),
        default=ProjectStatus.DRAFT.value,
        nullable=False,
        index=True,
    )
    priority: Mapped[str] = mapped_column(
        String(20), default=ProjectPriority.MEDIUM.value, nullable=False, index=True
    )
    owner_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    budget: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), default=None)
    progress: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    start_date: Mapped[date | None] = mapped_column(Date, default=None)
    due_date: Mapped[date | None] = mapped_column(Date, default=None, index=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, default=None)

    owner = relationship("User", back_populates="owned_projects", foreign_keys=[owner_id])
    members = relationship(
        "User", secondary=project_members, lazy="selectin", backref="member_projects"
    )

    @property
    def is_overdue(self) -> bool:
        if self.due_date is None or self.status in (
            ProjectStatus.COMPLETED.value,
            ProjectStatus.ARCHIVED.value,
        ):
            return False
        return date.today() > self.due_date

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Project id={self.id} code={self.code!r} status={self.status!r}>"
