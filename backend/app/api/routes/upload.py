from fastapi import APIRouter, Depends, HTTPException, Query
from supabase import Client
from datetime import datetime, timezone
from app.db.client import get_supabase_client
from app.workers.upload_worker import process_upload_worker_task
from app.api.deps.auth import get_current_user

router = APIRouter()

@router.post("/{video_id}")
def trigger_video_upload(
    video_id: str,
    privacy: str = Query("private", description="Video privacy: private, unlisted, or public"),
    supabase: Client = Depends(get_supabase_client),
    _user=Depends(get_current_user),
):
    try:
        response = supabase.table("videos").select("*").eq("id", video_id).execute()
        if not response.data:
            raise HTTPException(status_code=404, detail="Video not found")
            
        video = response.data[0]
        
        # Idempotency: already uploaded
        if video.get("youtube_video_id"):
            raise HTTPException(
                status_code=409,
                detail="Video already uploaded to YouTube"
            )
        
        # Idempotency: currently uploading
        if video.get("status") == "uploading":
            raise HTTPException(
                status_code=409,
                detail="Upload already in progress"
            )
        
        if video.get("status") not in ("pending_review", "ready_to_upload"):
            raise HTTPException(
                status_code=400,
                detail=f"Cannot upload video in '{video.get('status')}' state"
            )
        
        # Validate privacy setting
        if privacy not in ("private", "unlisted", "public"):
            privacy = "private"
            
        # Dispatch Celery background task with privacy setting
        process_upload_worker_task.delay(
            video_id=video_id,
            drive_file_id=video.get("drive_file_id"),
            metadata={
                "title": video.get("title"),
                "description": video.get("description"),
                "tags": video.get("tags")
            },
            privacy=privacy
        )
        
        return {"message": "Upload initiated via Celery worker", "video_id": video_id}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


@router.post("/{video_id}/cancel")
def cancel_video_upload(
    video_id: str,
    supabase: Client = Depends(get_supabase_client),
    _user=Depends(get_current_user),
):
    """Mark an upload as cancelled so worker can stop and user can retry later."""
    try:
        response = supabase.table("videos").select("*").eq("id", video_id).execute()
        if not response.data:
            raise HTTPException(status_code=404, detail="Video not found")

        video = response.data[0]
        if video.get("status") != "uploading":
            raise HTTPException(
                status_code=400,
                detail=f"Cannot cancel video in '{video.get('status')}' state",
            )

        supabase.table("videos").update(
            {
                "status": "cancelled",
                "last_error": "Cancelled by user",
                "upload_completed_at": datetime.now(timezone.utc).isoformat(),
            }
        ).eq("id", video_id).execute()

        return {"message": "Upload cancelled", "video_id": video_id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


@router.post("/{video_id}/retry")
def retry_failed_upload(
    video_id: str,
    supabase: Client = Depends(get_supabase_client),
    _user=Depends(get_current_user),
):
    """
    Retry a failed or cancelled upload.
    Resets the video status to 'ready_to_upload' and clears the error message.
    """
    try:
        response = supabase.table("videos").select("*").eq("id", video_id).execute()
        if not response.data:
            raise HTTPException(status_code=404, detail="Video not found")

        video = response.data[0]
        
        # Can only retry failed, cancelled, or once after cancel
        if video.get("status") not in ("failed", "cancelled"):
            raise HTTPException(
                status_code=400,
                detail=f"Cannot retry video in '{video.get('status')}' state. Only failed or cancelled uploads can be retried.",
            )
        
        # Already uploaded successfully, cannot retry
        if video.get("youtube_video_id"):
            raise HTTPException(
                status_code=409,
                detail="Video already uploaded to YouTube. Cannot retry.",
            )
        
        # Reset the video to pending upload
        supabase.table("videos").update(
            {
                "status": "pending_review",
                "last_error": None,
                "upload_started_at": None,
                "upload_completed_at": None,
            }
        ).eq("id", video_id).execute()

        # Optionally: dispatch Celery task to retry immediately
        # Uncomment if you want automatic retry
        # process_upload_worker_task.delay(
        #     video_id=video_id,
        #     drive_file_id=video.get("drive_file_id"),
        #     metadata={
        #         "title": video.get("title"),
        #         "description": video.get("description"),
        #         "tags": video.get("tags")
        #     }
        # )

        return {
            "message": "Upload reset for retry",
            "video_id": video_id,
            "status": "pending_review"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
