import asyncio
import os
import json
import logging
import random
import uuid
from datetime import datetime, timezone
from app.db.client import get_supabase_client
from app.core.state_machine import ensure_transition
from app.services.storage.drive_service import download_video_from_drive
from app.services.upload.provider import get_default_upload_provider

logger = logging.getLogger(__name__)

# Enforce a single upload job at a time across the API process.
upload_execution_lock = asyncio.Lock()


def _log(level: str, message: str, **fields):
    payload = {"message": message, **fields}
    line = json.dumps(payload, default=str)
    if level == "error":
        logger.error(line)
    elif level == "warning":
        logger.warning(line)
    else:
        logger.info(line)


def _is_permanent_error(exc: Exception) -> bool:
    """Return True for errors that should not be retried."""
    # googleapiclient HttpError exposes status_code in different shapes.
    status_code = getattr(exc, "status_code", None)
    if status_code is None:
        resp = getattr(exc, "resp", None)
        status_code = getattr(resp, "status", None)

    if isinstance(status_code, int):
        # Most 4xx errors except rate-limit are permanent for this task payload.
        if 400 <= status_code < 500 and status_code != 429:
            return True

    message = str(exc).lower()
    permanent_markers = [
        "file not found",
        "invalid",
        "insufficient permissions",
        "invalid_grant",
        "unauthorized",
        "forbidden",
    ]
    return any(marker in message for marker in permanent_markers)


def _get_video_status(supabase, video_id: str):
    result = supabase.table("videos").select("status").eq("id", video_id).execute()
    if not result.data:
        return None
    return result.data[0].get("status")


def _update_uploaded_state(supabase, video_id: str, youtube_id: str):
    payload = {
        "status": "uploaded",
        "youtube_video_id": youtube_id,
        "upload_completed_at": datetime.now(timezone.utc).isoformat(),
        "last_error": None,
    }
    supabase.table("videos").update(payload).eq("id", video_id).execute()

async def _run_upload_worker_task(video_id: str, drive_file_id: str, metadata: dict, privacy: str = "private"):
    """Run upload workflow in-process with bounded retries and cooperative cancel."""
    supabase = get_supabase_client()
    provider = get_default_upload_provider()

    task_id = f"bg-{video_id}-{uuid.uuid4().hex[:8]}"
    retries = 0

    while True:
        local_path = f"/tmp/{video_id}.mp4"
        try:
            row_res = supabase.table("videos").select("status,youtube_video_id").eq("id", video_id).limit(1).execute()
            if not row_res.data:
                _log("warning", "Task skipped, video row not found", video_id=video_id, task_id=task_id, status="skipped")
                return

            current = row_res.data[0]
            current_status = current.get("status") or "pending_review"
            if current.get("youtube_video_id"):
                _log("info", "Task skipped, video already uploaded", video_id=video_id, task_id=task_id, status="uploaded")
                return

            if current_status in {"pending_review", "ready_to_upload"}:
                ensure_transition(current_status, "uploading")
                # Atomic claim only when transitioning from pre-upload states.
                update_res = supabase.table("videos").update({
                    "status": "uploading",
                    "upload_started_at": datetime.now(timezone.utc).isoformat(),
                }).eq("id", video_id).eq("status", current_status).execute()

                if not update_res.data:
                    _log("info", "Task skipped, video already claimed or non-uploadable", video_id=video_id, task_id=task_id, status="skipped")
                    return
            elif current_status != "uploading":
                _log("info", "Task skipped, non-uploadable state", video_id=video_id, task_id=task_id, status=current_status)
                return

            # Cooperative cancel: stop early if API already marked this upload cancelled.
            if _get_video_status(supabase, video_id) == "cancelled":
                _log("info", "Task cancelled before download", video_id=video_id, task_id=task_id, status="cancelled")
                return

            _log("info", "Starting Drive download", video_id=video_id, task_id=task_id, drive_file_id=drive_file_id)
            await asyncio.to_thread(download_video_from_drive, drive_file_id, local_path)

            _log("info", "Starting provider upload", video_id=video_id, task_id=task_id, provider="youtube", privacy=privacy)
            youtube_id = await asyncio.to_thread(provider.upload, local_path, metadata, privacy=privacy)

            # Do not overwrite a cancellation that happened while upload was running.
            if _get_video_status(supabase, video_id) == "cancelled":
                _log("info", "Upload finished but state is cancelled; preserving cancelled state", video_id=video_id, task_id=task_id, status="cancelled")
                return

            _log("info", "Upload successful", video_id=video_id, task_id=task_id, youtube_id=youtube_id, status="uploaded")
            _update_uploaded_state(supabase, video_id, youtube_id)
            return

        except Exception as exc:
            _log("error", "Upload task failed", video_id=video_id, task_id=task_id, error_type=type(exc).__name__, error=str(exc))
            if _get_video_status(supabase, video_id) == "cancelled":
                _log("info", "Error occurred after cancellation; preserving cancelled state", video_id=video_id, task_id=task_id, status="cancelled")
                return
            if _is_permanent_error(exc):
                _log("error", "Permanent failure detected; not retrying", video_id=video_id, task_id=task_id, error_type=type(exc).__name__)
                supabase.table("videos").update({
                    "status": "failed",
                    "last_error": f"permanent_failure: {str(exc)}",
                    "upload_completed_at": datetime.now(timezone.utc).isoformat(),
                }).eq("id", video_id).execute()
                return

            if retries >= 3:
                _log("error", "Max retries exceeded", video_id=video_id, task_id=task_id, status="failed")
                supabase.table("videos").update({
                    "status": "failed",
                    "last_error": f"max_retries_exceeded: {str(exc)}",
                    "upload_completed_at": datetime.now(timezone.utc).isoformat(),
                }).eq("id", video_id).execute()
                return

            retry_in = ((2 ** retries) * 5) + random.randint(0, 3)
            retries += 1
            _log("warning", "Transient failure, retrying", video_id=video_id, task_id=task_id, retry_in=retry_in)
            supabase.table("videos").update({
                "last_error": f"transient_failure_retrying: {str(exc)}",
            }).eq("id", video_id).execute()
            await asyncio.sleep(retry_in)
        finally:
            # Always clean up temp file before potential retry.
            if os.path.exists(local_path):
                os.remove(local_path)
                _log("info", "Temporary file cleaned", video_id=video_id, task_id=task_id, path=local_path)


async def process_upload_worker_task(
    video_id: str,
    drive_file_id: str,
    metadata: dict,
    privacy: str = "private",
    lock_already_acquired: bool = False,
):
    if lock_already_acquired:
        try:
            await _run_upload_worker_task(video_id, drive_file_id, metadata, privacy)
        finally:
            if upload_execution_lock.locked():
                upload_execution_lock.release()
        return

    async with upload_execution_lock:
        await _run_upload_worker_task(video_id, drive_file_id, metadata, privacy)
