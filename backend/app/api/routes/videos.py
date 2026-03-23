from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional
from supabase import Client
from datetime import datetime, timezone
from app.db.schemas import VideoUpdate, VideoCreate
from app.db.client import get_supabase_client
from app.services.processing.validator import validate_youtube_metadata, validate_drive_file_id
from app.api.deps.auth import get_current_user
from app.api.deps.rate_limit import persisted_rate_limit_dependency
from app.api.response import error_detail, success_response

router = APIRouter()

# Valid video statuses
VALID_STATUSES = {
    "pending_review",
    "ready_to_upload",
    "uploading",
    "uploaded",
    "failed",
    "cancelled",
}

def _normalize_video_row(row: dict) -> dict:
    """Coerce partially invalid rows into the API contract expected by frontend."""
    if not isinstance(row, dict):
        return {
            "id": "",
            "drive_file_id": "",
            "title": None,
            "description": None,
            "tags": [],
            "status": "pending_review",
            "youtube_video_id": None,
            "upload_started_at": None,
            "upload_completed_at": None,
            "last_error": None,
            "created_at": None,
            "updated_at": None,
        }

    raw_tags = row.get("tags")
    if isinstance(raw_tags, list):
        tags = [str(tag) for tag in raw_tags if tag is not None]
    elif isinstance(raw_tags, str):
        tags = [part.strip() for part in raw_tags.split(",") if part.strip()]
    else:
        tags = []

    status = row.get("status") if isinstance(row.get("status"), str) else "pending_review"
    if status not in VALID_STATUSES:
        status = "pending_review"

    youtube_id = row.get("youtube_video_id")

    return {
        "id": str(row.get("id") or ""),
        "drive_file_id": str(row.get("drive_file_id") or ""),
        "title": str(row.get("title")) if row.get("title") is not None else None,
        "description": str(row.get("description")) if row.get("description") is not None else None,
        "tags": tags,
        "status": status,
        "youtube_video_id": str(youtube_id) if youtube_id is not None else None,
        "upload_started_at": row.get("upload_started_at"),
        "upload_completed_at": row.get("upload_completed_at"),
        "last_error": str(row.get("last_error")) if row.get("last_error") is not None else None,
        "created_at": row.get("created_at"),
        "updated_at": row.get("updated_at"),
    }

@router.get("/{video_id}")
def get_video_by_id(
    video_id: str,
    supabase: Client = Depends(get_supabase_client),
    _user=Depends(get_current_user),
    _rl=Depends(
        persisted_rate_limit_dependency(
            setting_key="rate_limit_general_per_minute",
            default_limit=120,
        )
    ),
):
    """
    Get a single video by ID. Efficient endpoint for viewing video details.
    Reduces database query payload compared to fetching all videos.
    """
    try:
        response = supabase.table("videos").select("*").eq("id", video_id).execute()
        if not response.data:
            raise HTTPException(
                status_code=404,
                detail=error_detail(code="resource_not_found", message="Video not found"),
            )
        return success_response(data=_normalize_video_row(response.data[0]), message="Video loaded")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=error_detail(code="dependency_unavailable", message="Database dependency unavailable"),
        )


@router.get("/")
def list_videos(
    status: Optional[str] = Query(None, description="Filter by video status. Use 'all' to load all videos."),
    load_all: Optional[bool] = Query(False, description="Load all videos regardless of status"),
    limit: int = Query(50, ge=1, le=200, description="Number of rows to return"),
    offset: int = Query(0, ge=0, description="Row offset for pagination"),
    supabase: Client = Depends(get_supabase_client),
    _user=Depends(get_current_user),
    _rl=Depends(
        persisted_rate_limit_dependency(
            setting_key="rate_limit_general_per_minute",
            default_limit=120,
        )
    ),
):
    """
    Get videos with intelligent loading.
    
    By default, returns only unuploaded/pending videos to avoid over-fetching.
    Use load_all=true or status=all to load all videos on-demand.
    For single video retrieval, use GET /{video_id} instead.
    """
    try:
        query = supabase.table("videos").select("*")
        
        # Default: load only unuploaded/pending states
        if not load_all and status != "all" and status is None:
            query = query.in_("status", ["pending_review", "ready_to_upload", "uploading", "failed", "cancelled"])
        elif status and status != "all":
            # Filter by specific status
            if status not in VALID_STATUSES:
                raise HTTPException(
                    status_code=400,
                    detail=error_detail(code="validation_failed", message=f"Invalid status: {status}"),
                )
            query = query.eq("status", status)
        # else: load_all=true or status=all, so load everything
        
        response = query.order("created_at", desc=True).range(offset, offset + limit - 1).execute()
        
        data = response.data or []
        if not isinstance(data, list):
            raise HTTPException(
                status_code=500,
                detail=error_detail(code="internal_error", message="Invalid videos response format"),
            )
        
        normalized = [_normalize_video_row(item) for item in data]
        return success_response(
            data=normalized,
            message="Videos loaded",
            meta={
                "limit": limit,
                "offset": offset,
                "count": len(normalized),
            },
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=error_detail(code="dependency_unavailable", message="Database dependency unavailable"),
        )


@router.post("/")
def create_video(
    video_create: VideoCreate,
    supabase: Client = Depends(get_supabase_client),
    _user=Depends(get_current_user),
    _rl=Depends(
        persisted_rate_limit_dependency(
            setting_key="rate_limit_general_per_minute",
            default_limit=120,
        )
    ),
):
    """
    Create a new video in the database with initial metadata.
    The video starts in 'pending_review' status and can be edited before upload.
    """
    try:
        # Validate drive file ID
        drive_error = validate_drive_file_id(video_create.drive_file_id)
        if drive_error:
            raise HTTPException(
                status_code=422,
                detail=error_detail(
                    code="validation_failed",
                    message="Validation failed",
                    details={"field": "drive_file_id", "error": drive_error},
                ),
            )
        
        # Validate metadata
        validation_errors = validate_youtube_metadata(
            title=video_create.title,
            description=video_create.description,
            tags=video_create.tags
        )
        if validation_errors:
            raise HTTPException(
                status_code=422,
                detail=error_detail(
                    code="validation_failed",
                    message="Validation failed",
                    details={"validation_errors": validation_errors},
                ),
            )
        
        # Prepare video data
        video_data = {
            "drive_file_id": video_create.drive_file_id.strip(),
            "title": video_create.title.strip(),
            "description": video_create.description.strip(),
            "tags": video_create.tags or [],
            "status": "pending_review",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        
        # Insert into database
        response = supabase.table("videos").insert(video_data).execute()
        
        if not response.data:
            raise HTTPException(
                status_code=500,
                detail=error_detail(code="internal_error", message="Failed to create video"),
            )
        
        return success_response(data=_normalize_video_row(response.data[0]), message="Video created")
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=error_detail(code="dependency_unavailable", message="Database dependency unavailable"),
        )


@router.patch("/{video_id}")
def update_video_metadata(
    video_id: str,
    video_update: VideoUpdate,
    supabase: Client = Depends(get_supabase_client),
    _user=Depends(get_current_user),
    _rl=Depends(
        persisted_rate_limit_dependency(
            setting_key="rate_limit_general_per_minute",
            default_limit=120,
        )
    ),
):
    """Update video metadata (title, description, tags). Only allowed for non-uploaded videos."""
    update_data = video_update.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(
            status_code=400,
            detail=error_detail(code="validation_failed", message="No metadata provided for update"),
        )

    # First, check the current video status
    try:
        existing = supabase.table("videos").select("*").eq("id", video_id).execute()
        if not existing.data:
            raise HTTPException(
                status_code=404,
                detail=error_detail(code="resource_not_found", message="Video not found"),
            )
        
        video = existing.data[0]
        current_status = video.get("status", "pending_review")
        
        # Prevent edits to uploaded videos
        if current_status == "uploaded":
            raise HTTPException(
                status_code=403,
                detail=error_detail(
                    code="invalid_state_transition",
                    message="Cannot edit metadata for uploaded videos",
                ),
            )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=error_detail(code="dependency_unavailable", message="Database dependency unavailable"),
        )

    validation_errors = validate_youtube_metadata(
        title=update_data.get("title"),
        description=update_data.get("description"),
        tags=update_data.get("tags")
    )
    if validation_errors:
        raise HTTPException(
            status_code=422,
            detail=error_detail(
                code="validation_failed",
                message="Validation failed",
                details={"validation_errors": validation_errors},
            ),
        )

    try:
        response = supabase.table("videos").update(update_data).eq("id", video_id).execute()
        if not response.data:
            raise HTTPException(
                status_code=404,
                detail=error_detail(code="resource_not_found", message="Video not found"),
            )
        return success_response(data=_normalize_video_row(response.data[0]), message="Video updated")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=error_detail(code="dependency_unavailable", message="Database dependency unavailable"),
        )


@router.delete("/{video_id}", status_code=200)
def delete_video(
    video_id: str,
    supabase: Client = Depends(get_supabase_client),
    _user=Depends(get_current_user),
    _rl=Depends(
        persisted_rate_limit_dependency(
            setting_key="rate_limit_general_per_minute",
            default_limit=120,
        )
    ),
):
    """
    Delete a video from the database.
    Only allows deletion of videos that are NOT uploaded.
    Deletable statuses: pending_review, ready_to_upload, failed, cancelled.
    """
    # Ensure video exists
    try:
        existing = supabase.table("videos").select("*").eq("id", video_id).execute()
        if not existing.data:
            raise HTTPException(
                status_code=404,
                detail=error_detail(code="resource_not_found", message="Video not found"),
            )
        
        video = existing.data[0]
        current_status = video.get("status", "pending_review")
        
        # Prevent deletion of uploaded or uploading videos
        if current_status in ["uploaded", "uploading"]:
            raise HTTPException(
                status_code=403,
                detail=error_detail(
                    code="invalid_state_transition",
                    message=f"Cannot delete videos with status '{current_status}'. Only pending, failed, or cancelled videos can be deleted.",
                ),
            )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=error_detail(code="dependency_unavailable", message="Database dependency unavailable"),
        )
    
    # Delete the video
    try:
        supabase.table("videos").delete().eq("id", video_id).execute()
        return success_response(data={"video_id": video_id}, message="Video deleted")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=error_detail(code="dependency_unavailable", message="Database dependency unavailable"),
        )
