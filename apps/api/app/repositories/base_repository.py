"""Generic repository: CRUD + filtered pagination for any model."""

from typing import Generic, TypeVar

from sqlalchemy import func, inspect
from sqlalchemy.orm import Session

from app.database.base import Base

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    """Data-access primitives shared by all repositories."""

    def __init__(self, model: type[ModelType]) -> None:
        self.model = model

    # --- Reads -------------------------------------------------------------

    def get(self, db: Session, entity_id: int) -> ModelType | None:
        return db.get(self.model, entity_id)

    def exists(self, db: Session, **criteria: object) -> bool:
        query = db.query(self.model)
        for column_name, value in criteria.items():
            query = query.filter(getattr(self.model, column_name) == value)
        return db.query(query.exists()).scalar()

    def count(self, db: Session, **criteria: object) -> int:
        query = db.query(func.count(self.model.id))
        for column_name, value in criteria.items():
            query = query.filter(getattr(self.model, column_name) == value)
        return int(query.scalar() or 0)

    def get_multi(
        self,
        db: Session,
        *,
        page: int = 1,
        size: int = 20,
        filters: dict[str, object] | None = None,
        order_by: str = "-created_at",
    ) -> tuple[list[ModelType], int]:
        """Return ``(items, total)`` applying equality filters + ordering."""
        query = db.query(self.model)
        columns = {column.key for column in inspect(self.model).mapper.column_attrs}
        for column_name, value in (filters or {}).items():
            if value is None:
                continue
            if column_name in columns:
                query = query.filter(getattr(self.model, column_name) == value)

        order_column = order_by.lstrip("-")
        if order_column in columns:
            column = getattr(self.model, order_column)
            query = query.order_by(column.desc() if order_by.startswith("-") else column.asc())

        total = query.count()
        offset = (page - 1) * size
        return query.offset(offset).limit(size).all(), total

    # --- Writes --------------------------------------------------------------

    def create(self, db: Session, data: dict) -> ModelType:
        instance = self.model(**data)
        db.add(instance)
        db.commit()
        db.refresh(instance)
        return instance

    def update(self, db: Session, *, db_obj: ModelType, data: dict) -> ModelType:
        """Apply only the provided keys to ``db_obj``."""
        for key, value in data.items():
            setattr(db_obj, key, value)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def remove(self, db: Session, *, entity_id: int) -> ModelType | None:
        instance = self.get(db, entity_id)
        if instance is not None:
            db.delete(instance)
            db.commit()
        return instance
