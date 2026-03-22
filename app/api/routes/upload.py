import os
from fastapi import APIRouter, Depends, HTTPException
from supabase import Client
from app.db.client import get_supabase_client
from app.workers.upload_worker import process_upload_worker_task

router = APIRouter()

@router.post("/{video_id}")
def trigger_video_upload(
    video_id: str,
    supabase: Client = Depends(get_supabase_client)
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
            
        # Dispatch Celery background task
        process_upload_worker_task.delay(
            video_id=video_id,
            drive_file_id=video.get("drive_file_id"),
            metadata={
                "title": video.get("title"),
                "description": video.get("description"),
                "tags": video.get("tags")
            }
        )
        
        return {"message": "Upload initiated via Celery worker", "video_id": video_id}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
