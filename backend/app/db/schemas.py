from pydantic import BaseModel, ConfigDict, field_validator
from typing import Optional, List
from datetime import datetime

class VideoBase(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[List[str]] = None
    status: str = "pending_review"

class VideoCreate(BaseModel):
    """Schema for creating a new video."""
    drive_file_id: str
    title: str
    description: str
    tags: Optional[List[str]] = None
    
    @field_validator("drive_file_id")
    @classmethod
    def validate_drive_file_id(cls, v):
        if not v or not v.strip():
            raise ValueError("drive_file_id cannot be empty")
        return v.strip()
    
    @field_validator("title")
    @classmethod
    def validate_title(cls, v):
        if not v or not v.strip():
            raise ValueError("title cannot be empty")
        if len(v.strip()) > 100:
            raise ValueError("title must be 100 characters or less")
        return v.strip()
    
    @field_validator("description")
    @classmethod
    def validate_description(cls, v):
        if not v or not v.strip():
            raise ValueError("description cannot be empty")
        if len(v.strip()) > 5000:
            raise ValueError("description must be 5000 characters or less")
        return v.strip()
    
    @field_validator("tags")
    @classmethod
    def validate_tags(cls, v):
        if v is None:
            return []
        if not isinstance(v, list):
            raise ValueError("tags must be a list")
        tags = [t.strip() for t in v if isinstance(t, str) and t.strip()]
        total_length = sum(len(tag) for tag in tags) + max(0, len(tags) - 1)
        if total_length > 500:
            raise ValueError("tags must be 500 characters or less combined")
        return tags

class VideoUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[List[str]] = None
    
    @field_validator("title")
    @classmethod
    def validate_title(cls, v):
        if v is not None and len(v.strip()) > 100:
            raise ValueError("title must be 100 characters or less")
        return v
    
    @field_validator("description")
    @classmethod
    def validate_description(cls, v):
        if v is not None and len(v.strip()) > 5000:
            raise ValueError("description must be 5000 characters or less")
        return v
    
    @field_validator("tags")
    @classmethod
    def validate_tags(cls, v):
        if v is None:
            return None
        if not isinstance(v, list):
            raise ValueError("tags must be a list")
        tags = [t.strip() for t in v if isinstance(t, str) and t.strip()]
        total_length = sum(len(tag) for tag in tags) + max(0, len(tags) - 1)
        if total_length > 500:
            raise ValueError("tags must be 500 characters or less combined")
        return tags

class MetadataRewriteRequest(BaseModel):
    title: str = ""
    description: str = ""
    tags: Optional[List[str]] = None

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


class AppSettingsBase(BaseModel):
    auto_upload_enabled: bool = False
    auto_upload_interval_seconds: int = 300
    video_privacy: str = "private"
    default_extra_tags: str = ""
    default_extra_description: str = ""
    rate_limit_upload_per_minute: int = 30
    rate_limit_metadata_per_minute: int = 20
    rate_limit_general_per_minute: int = 120

    @field_validator("auto_upload_interval_seconds")
    @classmethod
    def validate_poll_interval(cls, v):
        if v < 60 or v > 3600:
            raise ValueError("auto_upload_interval_seconds must be between 60 and 3600")
        return v

    @field_validator("video_privacy")
    @classmethod
    def validate_privacy(cls, v):
        if v not in {"private", "unlisted", "public"}:
            raise ValueError("video_privacy must be one of: private, unlisted, public")
        return v

    @field_validator(
        "rate_limit_upload_per_minute",
        "rate_limit_metadata_per_minute",
        "rate_limit_general_per_minute",
    )
    @classmethod
    def validate_rate_limit(cls, v):
        if v < 1 or v > 2000:
            raise ValueError("rate limits must be between 1 and 2000 requests per minute")
        return v


class AppSettingsResponse(AppSettingsBase):
    updated_at: Optional[datetime] = None


class AppSettingsUpdate(BaseModel):
    auto_upload_enabled: Optional[bool] = None
    auto_upload_interval_seconds: Optional[int] = None
    video_privacy: Optional[str] = None
    default_extra_tags: Optional[str] = None
    default_extra_description: Optional[str] = None
    rate_limit_upload_per_minute: Optional[int] = None
    rate_limit_metadata_per_minute: Optional[int] = None
    rate_limit_general_per_minute: Optional[int] = None

    @field_validator("auto_upload_interval_seconds")
    @classmethod
    def validate_poll_interval(cls, v):
        if v is None:
            return v
        if v < 60 or v > 3600:
            raise ValueError("auto_upload_interval_seconds must be between 60 and 3600")
        return v

    @field_validator("video_privacy")
    @classmethod
    def validate_privacy(cls, v):
        if v is None:
            return v
        if v not in {"private", "unlisted", "public"}:
            raise ValueError("video_privacy must be one of: private, unlisted, public")
        return v

    @field_validator(
        "rate_limit_upload_per_minute",
        "rate_limit_metadata_per_minute",
        "rate_limit_general_per_minute",
    )
    @classmethod
    def validate_rate_limit(cls, v):
        if v is None:
            return v
        if v < 1 or v > 2000:
            raise ValueError("rate limits must be between 1 and 2000 requests per minute")
        return v
