import os
import logging
from datetime import datetime, timezone
from app.workers.celery_app import celery_app
from app.db.client import get_supabase_client
from app.services.storage.drive_service import download_video_from_drive
from app.services.upload.youtube_service import upload_video_to_youtube

logger = logging.getLogger(__name__)

@celery_app.task(bind=True, max_retries=3, acks_late=True)
def process_upload_worker_task(self, video_id: str, drive_file_id: str, metadata: dict):
    supabase = get_supabase_client()
    local_path = f"/tmp/{video_id}.mp4"
    log_prefix = f"[VideoID: {video_id}]"
    
    try:
        # Race-condition guard: re-check before doing work
        row = supabase.table("videos").select("youtube_video_id, status").eq("id", video_id).execute()
        if row.data and row.data[0].get("youtube_video_id"):
            logger.info(f"{log_prefix} Skipping: already has youtube_video_id")
            return
        
        supabase.table("videos").update({
            "status": "uploading",
            "upload_started_at": datetime.now(timezone.utc).isoformat()
        }).eq("id", video_id).execute()
        
        logger.info(f"{log_prefix} Starting Drive download ({drive_file_id}) -> {local_path}")
        download_video_from_drive(drive_file_id, local_path)
        
        logger.info(f"{log_prefix} Starting YouTube upload")
        youtube_id = upload_video_to_youtube(local_path, metadata)
        
        logger.info(f"{log_prefix} Success: Uploaded to YouTube with ID {youtube_id}")
        supabase.table("videos").update({
            "status": "uploaded",
            "youtube_video_id": youtube_id,
            "upload_completed_at": datetime.now(timezone.utc).isoformat(),
            "last_error": None  # Clear any previous errors on success
        }).eq("id", video_id).execute()
        
    except Exception as exc:
        logger.error(f"{log_prefix} Upload task failed: {exc}", exc_info=True)
        try:
            retry_in = (2 ** self.request.retries) * 5
            logger.info(f"{log_prefix} Retrying in {retry_in} seconds...")
            self.retry(exc=exc, countdown=retry_in)
        except self.MaxRetriesExceededError:
            logger.error(f"{log_prefix} Max retries exceeded. Marking as failed.")
            supabase.table("videos").update({
                "status": "failed",
                "last_error": str(exc)
            }).eq("id", video_id).execute()
    finally:
        # Always clean up temp file
        if os.path.exists(local_path):
            os.remove(local_path)
            logger.info(f"{log_prefix} Cleaned up temporary file {local_path}")
