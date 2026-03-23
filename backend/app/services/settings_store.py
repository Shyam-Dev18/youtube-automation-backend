import json
import os
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
import fcntl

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
        "rate_limit_upload_per_minute": settings.DEFAULT_RATE_LIMIT_UPLOAD_PER_MINUTE,
        "rate_limit_metadata_per_minute": settings.DEFAULT_RATE_LIMIT_METADATA_PER_MINUTE,
        "rate_limit_general_per_minute": settings.DEFAULT_RATE_LIMIT_GENERAL_PER_MINUTE,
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
    merged["rate_limit_upload_per_minute"] = min(max(int(merged.get("rate_limit_upload_per_minute", settings.DEFAULT_RATE_LIMIT_UPLOAD_PER_MINUTE)), 1), 2000)
    merged["rate_limit_metadata_per_minute"] = min(max(int(merged.get("rate_limit_metadata_per_minute", settings.DEFAULT_RATE_LIMIT_METADATA_PER_MINUTE)), 1), 2000)
    merged["rate_limit_general_per_minute"] = min(max(int(merged.get("rate_limit_general_per_minute", settings.DEFAULT_RATE_LIMIT_GENERAL_PER_MINUTE)), 1), 2000)
    return merged


def _atomic_write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with open(tmp_path, "w", encoding="utf-8") as fp:
        fcntl.flock(fp.fileno(), fcntl.LOCK_EX)
        fp.write(json.dumps(payload, indent=2))
        fp.flush()
        os.fsync(fp.fileno())
        fcntl.flock(fp.fileno(), fcntl.LOCK_UN)
    os.replace(tmp_path, path)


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
        _atomic_write_json(path, normalized)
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
        _atomic_write_json(path, normalized)
        return normalized
