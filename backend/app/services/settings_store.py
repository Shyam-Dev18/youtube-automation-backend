import json
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

from app.core.config import settings


_lock = Lock()


def _store_path() -> Path:
    return Path(settings.SETTINGS_STORE_PATH)


def _defaults() -> dict:
    return {
        "auto_upload_enabled": settings.DEFAULT_AUTO_UPLOAD_ENABLED,
        "auto_upload_interval_seconds": settings.DEFAULT_AUTO_UPLOAD_INTERVAL_SECONDS,
        "video_privacy": settings.DEFAULT_VIDEO_PRIVACY,
        "default_extra_tags": settings.DEFAULT_EXTRA_TAGS,
        "default_extra_description": settings.DEFAULT_EXTRA_DESCRIPTION,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }


def _normalize(data: dict) -> dict:
    merged = _defaults()
    merged.update({k: v for k, v in data.items() if v is not None})

    if merged.get("video_privacy") not in {"private", "unlisted", "public"}:
        merged["video_privacy"] = "private"

    interval = int(merged.get("auto_upload_interval_seconds", 300))
    merged["auto_upload_interval_seconds"] = min(max(interval, 60), 3600)
    merged["auto_upload_enabled"] = bool(merged.get("auto_upload_enabled", False))
    merged["default_extra_tags"] = str(merged.get("default_extra_tags", "") or "")
    merged["default_extra_description"] = str(merged.get("default_extra_description", "") or "")
    return merged


def _load_settings_unlocked() -> dict:
    path = _store_path()
    if not path.exists():
        return _defaults()

    raw = path.read_text(encoding="utf-8")
    try:
        parsed = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        parsed = {}

    normalized = _normalize(parsed)
    if normalized != parsed:
        path.write_text(json.dumps(normalized, indent=2), encoding="utf-8")
    return normalized


def load_settings() -> dict:
    with _lock:
        return _load_settings_unlocked()


def update_settings(payload: dict) -> dict:
    path = _store_path()
    with _lock:
        current = _load_settings_unlocked()
        current.update({k: v for k, v in payload.items() if v is not None})
        current["updated_at"] = datetime.now(timezone.utc).isoformat()
        normalized = _normalize(current)
        normalized["updated_at"] = current["updated_at"]

        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(normalized, indent=2), encoding="utf-8")
        return normalized
