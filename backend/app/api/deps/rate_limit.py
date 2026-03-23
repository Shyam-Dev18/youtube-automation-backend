from __future__ import annotations

import time
from collections import defaultdict, deque
from threading import Lock

from fastapi import HTTPException, Request

from app.api.response import error_detail
from app.services.settings_store import load_settings

_BUCKETS: dict[str, deque[float]] = defaultdict(deque)
_BUCKET_LOCK = Lock()


def _consume(key: str, limit: int, window_seconds: int) -> tuple[bool, int]:
    now = time.time()
    cutoff = now - window_seconds

    with _BUCKET_LOCK:
        bucket = _BUCKETS[key]
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

        if len(bucket) >= limit:
            retry_after = int(max(1, window_seconds - (now - bucket[0])))
            return False, retry_after

        bucket.append(now)
        return True, 0


def rate_limit_dependency(limit: int, window_seconds: int):
    def _dependency(request: Request):
        client_ip = request.client.host if request.client else "unknown"
        route_key = f"{request.method}:{request.url.path}"
        key = f"{client_ip}:{route_key}"

        allowed, retry_after = _consume(key, limit=limit, window_seconds=window_seconds)
        if not allowed:
            raise HTTPException(
                status_code=429,
                detail=error_detail(
                    code="rate_limited",
                    message="Rate limit exceeded",
                    details={"retry_after_seconds": retry_after},
                ),
                headers={"Retry-After": str(retry_after)},
            )

    return _dependency


def persisted_rate_limit_dependency(
    *,
    setting_key: str,
    default_limit: int,
    window_seconds: int = 60,
):
    def _dependency(request: Request):
        settings = load_settings()
        configured_limit = settings.get(setting_key, default_limit)
        try:
            limit = int(configured_limit)
        except (TypeError, ValueError):
            limit = default_limit

        if limit < 1:
            limit = default_limit

        return rate_limit_dependency(limit=limit, window_seconds=window_seconds)(request)

    return _dependency
