from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "YouTube Upload Backend"
    SUPABASE_URL: str = "http://localhost:8000" # Defaults for dev/tests
    SUPABASE_KEY: str = "dummy-key"
    GEMINI_API_KEY: str = "dummy-gemini-key"
    GOOGLE_CREDENTIALS_FILE: str = "client_secrets.json"
    GOOGLE_TOKEN_FILE: str = "token.json"
    REDIS_URL: str = "redis://localhost:6379/0"
    
    model_config = SettingsConfigDict(env_file=".env")

settings = Settings()
