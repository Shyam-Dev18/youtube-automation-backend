from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from supabase import Client
from datetime import datetime, timezone
from app.core.state_machine import ensure_transition
from app.db.client import get_supabase_client
from app.api.deps.rate_limit import persisted_rate_limit_dependency
from app.api.response import error_detail, success_response
from app.services.settings_store import load_settings
from app.workers.upload_worker import process_upload_worker_task, upload_execution_lock
from app.api.deps.auth import get_current_user

router = APIRouter()


def _load_video_or_404(supabase: Client, video_id: str) -> dict:
    try:
        response = supabase.table("videos").select("*").eq("id", video_id).execute()
    except Exception:
        # Avoid leaking DB-level type mismatch errors for malformed IDs.
        raise HTTPException(
            status_code=404,
            detail=error_detail(code="resource_not_found", message="Video not found"),
        )

    if not response.data:
        raise HTTPException(
            status_code=404,
            detail=error_detail(code="resource_not_found", message="Video not found"),
        )

    return response.data[0]

@router.post("/{video_id}")
async def trigger_video_upload(
    video_id: str,
    background_tasks: BackgroundTasks,
    privacy: str | None = Query(None, description="Video privacy: private, unlisted, or public"),
    supabase: Client = Depends(get_supabase_client),
    _user=Depends(get_current_user),
    _rl=Depends(
        persisted_rate_limit_dependency(
            setting_key="rate_limit_upload_per_minute",
            default_limit=30,
        )
    ),
):
    try:
        video = _load_video_or_404(supabase, video_id)
        app_settings = load_settings()
        
        # Idempotency: already uploaded
        if video.get("youtube_video_id"):
            return success_response(
                data={
                    "video_id": video_id,
                    "idempotent": True,
                    "status": "uploaded",
                },
                message="Video already uploaded to YouTube",
            )
        
        # Idempotency: currently uploading
        if video.get("status") == "uploading":
            return success_response(
                data={
                    "video_id": video_id,
                    "idempotent": True,
                    "status": "uploading",
                },
                message="Upload already in progress",
            )
        
        if video.get("status") not in ("pending_review", "ready_to_upload"):
            raise HTTPException(
                status_code=400,
                detail=error_detail(
                    code="invalid_state_transition",
                    message=f"Cannot upload video in '{video.get('status')}' state",
                ),
            )
        
        effective_privacy = (privacy or app_settings.get("video_privacy") or "private").lower()
        if effective_privacy not in ("private", "unlisted", "public"):
            effective_privacy = "private"

        # Enforce transition validity without changing the current workflow.
        current_status = video.get("status") or "pending_review"
        ensure_transition(current_status, "ready_to_upload")

        if upload_execution_lock.locked():
            raise HTTPException(
                status_code=409,
                detail=error_detail(
                    code="conflict",
                    message="Another upload is already in progress",
                ),
            )

        await upload_execution_lock.acquire()
            
        try:
            background_tasks.add_task(
                process_upload_worker_task,
                video_id=video_id,
                drive_file_id=video.get("drive_file_id"),
                metadata={
                    "title": video.get("title"),
                    "description": video.get("description"),
                    "tags": video.get("tags"),
                },
                privacy=effective_privacy,
                lock_already_acquired=True,
            )
        except Exception:
            if upload_execution_lock.locked():
                upload_execution_lock.release()
            raise
        
        return success_response(
            data={"video_id": video_id, "status": "queued"},
            message="Upload initiated",
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=error_detail(
                code="dependency_unavailable",
                message="Upload dispatch failed due to dependency error",
            ),
        )


@router.post("/{video_id}/cancel")
def cancel_video_upload(
    video_id: str,
    supabase: Client = Depends(get_supabase_client),
    _user=Depends(get_current_user),
    _rl=Depends(
        persisted_rate_limit_dependency(
            setting_key="rate_limit_upload_per_minute",
            default_limit=30,
        )
    ),
):
    """Mark an upload as cancelled so worker can stop and user can retry later."""
    try:
        video = _load_video_or_404(supabase, video_id)
        ensure_transition(video.get("status") or "pending_review", "cancelled")

        supabase.table("videos").update(
            {
                "status": "cancelled",
                "last_error": "Cancelled by user",
                "upload_completed_at": datetime.now(timezone.utc).isoformat(),
            }
        ).eq("id", video_id).execute()

        return success_response(
            data={"video_id": video_id, "status": "cancelled"},
            message="Upload cancelled",
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=error_detail(code="dependency_unavailable", message="Database dependency unavailable"),
        )


@router.post("/{video_id}/retry")
def retry_failed_upload(
    video_id: str,
    supabase: Client = Depends(get_supabase_client),
    _user=Depends(get_current_user),
    _rl=Depends(
        persisted_rate_limit_dependency(
            setting_key="rate_limit_upload_per_minute",
            default_limit=30,
        )
    ),
):
    """
    Retry a failed or cancelled upload.
    Resets the video status to 'ready_to_upload' and clears the error message.
    """
    try:
        video = _load_video_or_404(supabase, video_id)
        
        # Can only retry failed, cancelled, or once after cancel
        if video.get("status") not in ("failed", "cancelled"):
            raise HTTPException(
                status_code=400,
                detail=error_detail(
                    code="invalid_state_transition",
                    message=f"Cannot retry video in '{video.get('status')}' state. Only failed or cancelled uploads can be retried.",
                ),
            )
        
        ensure_transition(video.get("status") or "pending_review", "pending_review")

        # Already uploaded successfully, cannot retry
        if video.get("youtube_video_id"):
            raise HTTPException(
                status_code=409,
                detail=error_detail(
                    code="invalid_state_transition",
                    message="Video already uploaded to YouTube. Cannot retry.",
                ),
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

        # Optionally: dispatch background upload task to retry immediately
        # Uncomment if you want automatic retry
        # background_tasks.add_task(process_upload_worker_task,
        #     video_id=video_id,
        #     drive_file_id=video.get("drive_file_id"),
        #     metadata={
        #         "title": video.get("title"),
        #         "description": video.get("description"),
        #         "tags": video.get("tags")
        #     }
        # )

        return success_response(
            data={
                "video_id": video_id,
                "status": "pending_review",
            },
            message="Upload reset for retry",
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=error_detail(code="dependency_unavailable", message="Database dependency unavailable"),
        )
