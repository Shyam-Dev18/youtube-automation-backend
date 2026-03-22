from fastapi import APIRouter, Depends, HTTPException
from app.db.schemas import (
    MetadataRewriteRequest, MetadataRewriteResponse,
    MetadataSanitizeRequest, MetadataSanitizeResponse,
)
from app.services.processing.rewriter import rewrite_video_metadata
from app.services.processing.sanitizer import sanitize_metadata
from app.core.config import settings
from app.api.deps.auth import get_current_user

router = APIRouter()

@router.post("/sanitize", response_model=MetadataSanitizeResponse)
def sanitize_metadata_endpoint(request: MetadataSanitizeRequest, _user=Depends(get_current_user)):
    """Clean metadata by removing watermarks/URLs/spam and appending extras."""
    if not request.title.strip() and not request.description.strip():
        raise HTTPException(status_code=400, detail="Must provide at least a title or description")
    
    try:
        result = sanitize_metadata(
            title=request.title,
            description=request.description,
            tags=request.tags,
            extra_tags=request.extra_tags,
            extra_description=request.extra_description,
        )
        return MetadataSanitizeResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

@router.post("/rewrite", response_model=MetadataRewriteResponse)
def rewrite_metadata(request: MetadataRewriteRequest, _user=Depends(get_current_user)):
    """AI-powered full rewrite with channel customization."""
    if not request.title.strip() and not request.description.strip():
        raise HTTPException(status_code=400, detail="Must provide at least a valid title or description")
        
    try:
        # Get channel-specific settings
        channel_handle = settings.DEFAULT_CHANNEL_HANDLE or None
        allowed_domains = settings.ALLOWED_DOMAINS or []
        
        result = rewrite_video_metadata(
            title=request.title,
            description=request.description,
            tags=request.tags,
            channel_handle=channel_handle,
            allowed_domains=allowed_domains
        )
        return MetadataRewriteResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")
