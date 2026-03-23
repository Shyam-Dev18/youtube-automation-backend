from __future__ import annotations

from typing import Any


def success_response(
    *,
    data: Any = None,
    message: str = "OK",
    meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "success": True,
        "message": message,
        "data": data,
        "meta": meta or {},
    }


def build_error_payload(
    *,
    code: str,
    message: str,
    details: Any = None,
    request_id: str | None = None,
) -> dict[str, Any]:
    return {
        "success": False,
        "error": {
            "code": code,
            "message": message,
            "details": details,
            "request_id": request_id,
        },
    }


def error_detail(
    *,
    code: str,
    message: str,
    details: Any = None,
) -> dict[str, Any]:
    """Return a structured HTTPException detail payload for global handlers."""
    return {
        "code": code,
        "message": message,
        "details": details,
    }
