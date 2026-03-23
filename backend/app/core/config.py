import os
from pathlib import Path
from pydantic import ConfigDict
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "YouTube Upload Backend"
    SUPABASE_URL: str = "http://localhost:8000" # Defaults for dev/tests
    SUPABASE_KEY: str = "dummy-key"
    GEMINI_API_KEY: str = "dummy-gemini-key"
    GOOGLE_CREDENTIALS_FILE: str = "client_secrets.json"
    GOOGLE_TOKEN_FILE: str = "token.json"
    REDIS_URL: str = "redis://localhost:6379/0"
    DEFAULT_CHANNEL_HANDLE: str = ""  # Set to your channel handle (e.g., "@MyChannel")
    ALLOWED_DOMAINS: str = ""  # Comma-separated list of allowed domains for links
    BACKEND_API_KEY: str = ""
    SETTINGS_STORE_PATH: str = "data/settings.json"
    DEFAULT_AUTO_UPLOAD_ENABLED: bool = False
    DEFAULT_AUTO_UPLOAD_INTERVAL_SECONDS: int = 300
    DEFAULT_VIDEO_PRIVACY: str = "private"
    DEFAULT_EXTRA_TAGS: str = ""
    DEFAULT_EXTRA_DESCRIPTION: str = ""
    DEFAULT_VIDEO_LANGUAGE: str = ""
    DEFAULT_VIDEO_CATEGORY_ID: str = "22"
    DEFAULT_VIDEO_LOCATION: str = ""
    DEFAULT_PLAYLIST_ID: str = ""
    DEFAULT_CAPTIONS_ENABLED: bool = False
    DEFAULT_MADE_FOR_KIDS: bool = False
    DEFAULT_RATE_LIMIT_UPLOAD_PER_MINUTE: int = 30
    DEFAULT_RATE_LIMIT_METADATA_PER_MINUTE: int = 20
    DEFAULT_RATE_LIMIT_GENERAL_PER_MINUTE: int = 120
    READINESS_TIMEOUT_SECONDS: int = 3
    
    model_config = SettingsConfigDict(
        env_file=str(Path(__file__).parent.parent.parent / ".env"),
        env_file_encoding="utf-8",
        extra="ignore"  # Ignore unknown fields from .env
    )

# Load config from environment
settings = Settings()

# Parse ALLOWED_DOMAINS from comma-separated string to list
_allowed_domains_str = settings.ALLOWED_DOMAINS.strip()
settings.ALLOWED_DOMAINS = [d.strip() for d in _allowed_domains_str.split(",") if d.strip()] if _allowed_domains_str else []

# Log if debug info is needed
if os.getenv("DEBUG_CONFIG"):
    print(f"Config loaded from: {Path(__file__).parent.parent.parent / '.env'}")
    print(f"GEMINI_API_KEY present: {bool(settings.GEMINI_API_KEY and settings.GEMINI_API_KEY != 'dummy-gemini-key')}")
