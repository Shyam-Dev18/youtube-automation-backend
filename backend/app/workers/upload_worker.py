import os
import logging
from datetime import datetime, timezone
from app.workers.celery_app import celery_app
from app.db.client import get_supabase_client
from app.services.storage.drive_service import download_video_from_drive
from app.services.upload.youtube_service import upload_video_to_youtube

logger = logging.getLogger(__name__)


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

@celery_app.task(bind=True, max_retries=3, acks_late=True)
def process_upload_worker_task(self, video_id: str, drive_file_id: str, metadata: dict, privacy: str = "private"):
    supabase = get_supabase_client()
    local_path = f"/tmp/{video_id}.mp4"
    log_prefix = f"[VideoID: {video_id}]"
    
    try:
        # Atomic single-flight guard: try to set to 'uploading', but ONLY if it's currently pending/ready.
        # If another worker already claimed it, this update will affect 0 rows and return empty data.
        update_res = supabase.table("videos").update({
            "status": "uploading",
            "upload_started_at": datetime.now(timezone.utc).isoformat()
        }).eq("id", video_id).in_("status", ["pending_review", "ready_to_upload"]).execute()
        
        if not update_res.data:
            logger.info(f"{log_prefix} Skipping: Video is not in an uploadable state or already claimed by another worker.")
            return

        # Cooperative cancel: stop early if API already marked this upload cancelled.
        if _get_video_status(supabase, video_id) == "cancelled":
            logger.info(f"{log_prefix} Cancelled before download, skipping upload.")
            return
        
        logger.info(f"{log_prefix} Starting Drive download ({drive_file_id}) -> {local_path}")
        download_video_from_drive(drive_file_id, local_path)
        
        logger.info(f"{log_prefix} Starting YouTube upload")
        youtube_id = upload_video_to_youtube(local_path, metadata, privacy=privacy)

        # Do not overwrite a cancellation that happened while upload was running.
        if _get_video_status(supabase, video_id) == "cancelled":
            logger.info(f"{log_prefix} Upload finished but record is cancelled; preserving cancelled state.")
            return
        
        logger.info(f"{log_prefix} Success: Uploaded to YouTube with ID {youtube_id}")
        _update_uploaded_state(supabase, video_id, youtube_id)
        
    except Exception as exc:
        logger.error(f"{log_prefix} Upload task failed: {exc}", exc_info=True)
        if _get_video_status(supabase, video_id) == "cancelled":
            logger.info(f"{log_prefix} Error after cancellation; leaving status as cancelled.")
            return
        if _is_permanent_error(exc):
            logger.error(f"{log_prefix} Permanent failure detected. Marking as failed without retry.")
            supabase.table("videos").update({
                "status": "failed",
                "last_error": str(exc),
                "upload_completed_at": datetime.now(timezone.utc).isoformat(),
            }).eq("id", video_id).execute()
            return

        try:
            retry_in = (2 ** self.request.retries) * 5
            logger.info(f"{log_prefix} Retrying in {retry_in} seconds...")
            supabase.table("videos").update({
                "last_error": f"Retrying after failure: {str(exc)}",
            }).eq("id", video_id).execute()
            self.retry(exc=exc, countdown=retry_in)
        except self.MaxRetriesExceededError:
            logger.error(f"{log_prefix} Max retries exceeded. Marking as failed.")
            supabase.table("videos").update({
                "status": "failed",
                "last_error": str(exc),
                "upload_completed_at": datetime.now(timezone.utc).isoformat(),
            }).eq("id", video_id).execute()
    finally:
        # Always clean up temp file
        if os.path.exists(local_path):
            os.remove(local_path)
            logger.info(f"{log_prefix} Cleaned up temporary file {local_path}")
