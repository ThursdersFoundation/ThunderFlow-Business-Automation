"""Settings repository: JSON-valued key/value store."""

from typing import Any

from sqlalchemy.orm import Session

from app.models.setting import Setting
from app.repositories.base_repository import BaseRepository


class SettingsRepository(BaseRepository[Setting]):
    def get_by_key(self, db: Session, key: str) -> Setting | None:
        return db.query(Setting).filter(Setting.key == key).first()

    def list_by_category(self, db: Session, category: str) -> list[Setting]:
        return (
            db.query(Setting)
            .filter(Setting.category == category)
            .order_by(Setting.key)
            .all()
        )

    def upsert(
        self, db: Session, *, key: str, value: Any, category: str = "general", updated_by: int | None = None
    ) -> Setting:
        setting = self.get_by_key(db, key)
        if setting is None:
            setting = Setting(key=key, value=value, category=category, updated_by=updated_by)
            db.add(setting)
        else:
            setting.value = value
            setting.updated_by = updated_by
            if category != "general":
                setting.category = category
        db.commit()
        db.refresh(setting)
        return setting

    def as_dict(self, db: Session) -> dict[str, Any]:
        return {setting.key: setting.value for setting in db.query(Setting).all()}


settings_repository = SettingsRepository(Setting)
