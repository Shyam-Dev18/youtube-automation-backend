import re
from typing import List, Optional
from urllib.parse import urlparse

def validate_youtube_metadata(
    title: str = None,
    description: str = None,
    tags: List[str] = None,
    allowed_domains: List[str] = None
) -> List[str]:
    """
    Comprehensive validation for YouTube metadata.
    
    Args:
        title: Video title
        description: Video description
        tags: List of tags
        allowed_domains: List of allowed domains for links in description
    
    Returns:
        List of validation error messages (empty if valid)
    """
    errors = []
    
    # Title validation
    if title:
        title = title.strip()
        if not title:
            errors.append("Title cannot be empty or whitespace only.")
        elif len(title) > 100:
            errors.append("Title exceeds maximum length of 100 characters.")
        elif len(title) < 3:
            errors.append("Title must be at least 3 characters long.")
    
    # Description validation
    if description:
        description = description.strip()
        if not description:
            errors.append("Description cannot be empty or whitespace only.")
        elif len(description) > 5000:
            errors.append("Description exceeds maximum length of 5000 characters.")
        elif len(description) < 10:
            errors.append("Description must be at least 10 characters long.")
        else:
            # Validate links in description if allowed_domains is provided
            if allowed_domains:
                url_pattern = r'https?://(?:www\.)?([a-zA-Z0-9-]+\.[a-zA-Z0-9-]+(?:\.[a-zA-Z]{2,})?)'
                urls = re.findall(url_pattern, description, re.IGNORECASE)
                for url in urls:
                    domain = url.lower()
                    if not any(domain.endswith(allowed.lower()) or allowed.lower().endswith(domain) for allowed in allowed_domains):
                        errors.append(f"Link domain '{url}' is not in the allowed list. Only links from {', '.join(allowed_domains)} are permitted.")
    
    # Tags validation
    if tags:
        if not isinstance(tags, list):
            errors.append("Tags must be a list.")
        else:
            for tag in tags:
                if not isinstance(tag, str):
                    errors.append(f"Tag '{tag}' must be a string.")
                elif len(tag.strip()) == 0:
                    errors.append("Tags cannot be empty or whitespace only.")
                elif len(tag) > 50:
                    errors.append(f"Tag '{tag}' exceeds maximum length of 50 characters.")
            
            # YouTube limit: 500 characters max for all tags combined
            total_length = sum(len(tag) for tag in tags) + max(0, len(tags) - 1)
            if total_length > 500:
                errors.append("Tags exceed total maximum length of 500 characters.")
    
    return errors


def validate_drive_file_id(drive_file_id: str) -> Optional[str]:
    """Validate Google Drive file ID format."""
    if not drive_file_id or not drive_file_id.strip():
        return "drive_file_id cannot be empty."
    
    # Google Drive IDs are typically 25+ characters of alphanumeric and special chars
    if len(drive_file_id.strip()) < 10:
        return "drive_file_id appears to be invalid (too short)."
    
    return None


def validate_config_completeness() -> List[str]:
    """Validate that all required configuration is present."""
    from app.core.config import settings
    
    errors = []
    
    if not settings.SUPABASE_URL or settings.SUPABASE_URL == "http://localhost:8000":
        errors.append("SUPABASE_URL not configured in .env")
    
    if not settings.SUPABASE_KEY or settings.SUPABASE_KEY == "dummy-key":
        errors.append("SUPABASE_KEY not configured in .env")
    
    if not settings.GEMINI_API_KEY or settings.GEMINI_API_KEY == "dummy-gemini-key":
        errors.append("GEMINI_API_KEY not configured in .env")
    
    if not settings.GOOGLE_CREDENTIALS_FILE:
        errors.append("GOOGLE_CREDENTIALS_FILE not configured in .env")
    
    if not settings.REDIS_URL or settings.REDIS_URL == "redis://localhost:6379/0":
        errors.append("REDIS_URL not configured in .env")
    
    return errors

