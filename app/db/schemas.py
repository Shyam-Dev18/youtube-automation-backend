from pydantic import BaseModel, ConfigDict
from typing import Optional, List
from datetime import datetime

class VideoBase(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[List[str]] = None
    status: str = "pending_review"

class VideoUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[List[str]] = None

class MetadataRewriteRequest(BaseModel):
    title: str = ""
    description: str = ""

class MetadataRewriteResponse(BaseModel):
    title: str
    description: str
    tags: List[str]

class MetadataSanitizeRequest(BaseModel):
    title: str = ""
    description: str = ""
    tags: Optional[List[str]] = None
    extra_tags: Optional[List[str]] = None
    extra_description: Optional[str] = None

class MetadataSanitizeResponse(BaseModel):
    title: str
    description: str
    tags: List[str]

class VideoResponse(VideoBase):
    id: str
    drive_file_id: str
    youtube_video_id: Optional[str] = None
    upload_started_at: Optional[datetime] = None
    upload_completed_at: Optional[datetime] = None
    last_error: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
