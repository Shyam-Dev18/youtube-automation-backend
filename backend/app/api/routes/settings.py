from fastapi import APIRouter, Depends

from app.api.deps.auth import get_current_user
from app.db.schemas import AppSettingsResponse, AppSettingsUpdate
from app.services.settings_store import load_settings, update_settings

router = APIRouter()


@router.get("/", response_model=AppSettingsResponse)
def get_app_settings(_user=Depends(get_current_user)):
    return load_settings()


@router.put("/", response_model=AppSettingsResponse)
def put_app_settings(payload: AppSettingsUpdate, _user=Depends(get_current_user)):
    return update_settings(payload.model_dump(exclude_unset=True))
