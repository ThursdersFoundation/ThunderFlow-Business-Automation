"""Application settings endpoints."""

from fastapi import APIRouter, Query

from app.api.v1.dependencies import DB, CurrentUser, RequireSettingsWrite
from app.schemas.settings import SettingOut, SettingUpdate, SettingsBulkUpdate
from app.services.settings_service import settings_service

router = APIRouter()


@router.get("", response_model=list[SettingOut], summary="List settings")
def list_settings(db: DB, actor: CurrentUser,
                  category: str | None = Query(default=None)) -> list[SettingOut]:
    settings = settings_service.list_settings(db, category=category)
    return [SettingOut(key=s.key, value=s.value, category=s.category, description=s.description)
            for s in settings]


@router.get("/{key}", response_model=SettingOut, summary="Get one setting")
def get_setting(key: str, db: DB, actor: CurrentUser) -> SettingOut:
    setting = settings_service.get_setting(db, key)
    return SettingOut(key=setting.key, value=setting.value, category=setting.category,
                      description=setting.description)


@router.put("/{key}", response_model=SettingOut, summary="Upsert a setting (admin)")
def update_setting(key: str, payload: SettingUpdate, db: DB, actor: RequireSettingsWrite) -> SettingOut:
    setting = settings_service.update_value(db, key, payload.value, actor=actor)
    return SettingOut(key=setting.key, value=setting.value, category=setting.category,
                      description=setting.description)


@router.put("", response_model=list[SettingOut], summary="Bulk upsert settings (admin)")
def update_settings_bulk(payload: SettingsBulkUpdate, db: DB, actor: RequireSettingsWrite) -> list[SettingOut]:
    updated = settings_service.update_bulk(
        db, [{"key": item.key, "value": item.value} for item in payload.items], actor=actor
    )
    return [SettingOut(key=s.key, value=s.value, category=s.category, description=s.description)
            for s in updated]
