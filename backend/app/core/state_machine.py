"""Video status state machine utilities for safe transition checks."""

from fastapi import HTTPException

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "pending_review": {"ready_to_upload", "uploading"},
    "ready_to_upload": {"uploading"},
    "uploading": {"uploaded", "failed", "cancelled"},
    "failed": {"ready_to_upload", "pending_review"},
    "cancelled": {"pending_review", "ready_to_upload"},
}


def can_transition(current: str, target: str) -> bool:
    """Return True if current -> target is a valid status transition."""
    return target in ALLOWED_TRANSITIONS.get(current, set())


def ensure_transition(current: str, target: str) -> None:
    if current == target:
        return
    if not can_transition(current, target):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status transition: {current} -> {target}",
        )
