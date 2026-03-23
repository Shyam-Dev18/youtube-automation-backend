from fastapi import APIRouter, Depends

from app.api.deps.auth import get_current_user
from app.api.deps.rate_limit import persisted_rate_limit_dependency
from app.api.response import success_response
from app.db.schemas import AppSettingsUpdate
from app.services.settings_store import load_settings, update_settings

router = APIRouter()


@router.get("/")
def get_app_settings(
    _user=Depends(get_current_user),
    _rl=Depends(
        persisted_rate_limit_dependency(
            setting_key="rate_limit_general_per_minute",
            default_limit=120,
        )
    ),
):
    return success_response(data=load_settings(), message="Settings loaded")


@router.put("/")
def put_app_settings(
    payload: AppSettingsUpdate,
    _user=Depends(get_current_user),
    _rl=Depends(
        persisted_rate_limit_dependency(
            setting_key="rate_limit_general_per_minute",
            default_limit=120,
        )
    ),
):
    updated = update_settings(payload.model_dump(exclude_unset=True))
    return success_response(data=updated, message="Settings updated")
