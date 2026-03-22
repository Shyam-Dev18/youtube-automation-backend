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
