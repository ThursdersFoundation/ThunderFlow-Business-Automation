"""Settings service: typed access to the JSON key/value store."""

from typing import Any

from app.core.constants import AuditAction
from app.models.setting import Setting
from app.models.user import User
from app.repositories.audit_repository import audit_repository
from app.repositories.settings_repository import settings_repository


class SettingsService:
    def list_settings(self, db, *, category: str | None = None) -> list[Setting]:
        if category:
            return settings_repository.list_by_category(db, category)
        return db.query(Setting).order_by(Setting.key).all()

    def get_value(self, db, key: str, default: Any = None) -> Any:
        setting = settings_repository.get_by_key(db, key)
        return setting.value if setting is not None else default

    def get_setting(self, db, key: str) -> Setting:
        setting = settings_repository.get_by_key(db, key)
        if setting is None:
            from app.core.exceptions import NotFoundError

            raise NotFoundError(f"Setting {key!r} does not exist")
        return setting

    def update_value(self, db, key: str, value: Any, *, actor: User,
                     ip: str | None = None, category: str = "general") -> Setting:
        setting = settings_repository.upsert(db, key=key, value=value, category=category, updated_by=actor.id)
        audit_repository.log(
            db,
            action=AuditAction.SETTING_UPDATED.value,
            resource_type="setting",
            resource_id=key,
            user_id=actor.id,
            ip_address=ip,
            detail={"key": key},
        )
        return setting

    def update_bulk(self, db, items: list[dict], *, actor: User, ip: str | None = None) -> list[Setting]:
        return [
            self.update_value(db, item["key"], item["value"], actor=actor, ip=ip)
            for item in items
        ]


settings_service = SettingsService()
