from fastapi import APIRouter, HTTPException
from app.db.schemas import (
    MetadataRewriteRequest, MetadataRewriteResponse,
    MetadataSanitizeRequest, MetadataSanitizeResponse,
)
from app.services.processing.rewriter import rewrite_video_metadata
from app.services.processing.sanitizer import sanitize_metadata

router = APIRouter()

@router.post("/sanitize", response_model=MetadataSanitizeResponse)
def sanitize_metadata_endpoint(request: MetadataSanitizeRequest):
    """Clean metadata by removing watermarks/URLs/spam and appending extras."""
    if not request.title.strip() and not request.description.strip():
        raise HTTPException(status_code=400, detail="Must provide at least a title or description")
    
    result = sanitize_metadata(
        title=request.title,
        description=request.description,
        tags=request.tags,
        extra_tags=request.extra_tags,
        extra_description=request.extra_description,
    )
    return MetadataSanitizeResponse(**result)

@router.post("/rewrite", response_model=MetadataRewriteResponse)
def rewrite_metadata(request: MetadataRewriteRequest):
    """AI-powered full rewrite (kept for backwards compatibility)."""
    if not request.title.strip() and not request.description.strip():
        raise HTTPException(status_code=400, detail="Must provide at least a valid title or description")
        
    try:
        result = rewrite_video_metadata(request.title, request.description)
        return MetadataRewriteResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception:
        raise HTTPException(status_code=500, detail="Internal server error")
