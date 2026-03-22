"""
Video status state machine.

Valid transitions:
  pending_review -> ready_to_upload
  ready_to_upload -> uploading
  uploading -> uploaded
  uploading -> failed
  failed -> ready_to_upload   (allow retry from failed)
"""

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "pending_review": {"ready_to_upload"},
    "ready_to_upload": {"uploading"},
    "uploading": {"uploaded", "failed"},
    "failed": {"ready_to_upload"},
}


def can_transition(current: str, target: str) -> bool:
    """Return True if current -> target is a valid status transition."""
    return target in ALLOWED_TRANSITIONS.get(current, set())
