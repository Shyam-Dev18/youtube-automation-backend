from fastapi import APIRouter, Depends, HTTPException
from typing import List
from supabase import Client
from app.db.schemas import VideoResponse, VideoUpdate
from app.db.client import get_supabase_client
from app.services.processing.validator import validate_youtube_metadata

router = APIRouter()

@router.get("/", response_model=List[VideoResponse])
def list_videos(status: str = "pending_review", supabase: Client = Depends(get_supabase_client)):
    try:
        response = supabase.table("videos").select("*").eq("status", status).execute()
        return response.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@router.patch("/{video_id}", response_model=VideoResponse)
def update_video_metadata(
    video_id: str,
    video_update: VideoUpdate,
    supabase: Client = Depends(get_supabase_client)
):
    update_data = video_update.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(status_code=400, detail="No metadata provided for update")

    validation_errors = validate_youtube_metadata(
        title=update_data.get("title"),
        description=update_data.get("description"),
        tags=update_data.get("tags")
    )
    if validation_errors:
        raise HTTPException(status_code=422, detail={"validation_errors": validation_errors})

    try:
        response = supabase.table("videos").update(update_data).eq("id", video_id).execute()
        if not response.data:
            raise HTTPException(status_code=404, detail="Video not found")
        return response.data[0]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
