from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import videos, metadata, upload, settings
from app.core.config import settings as app_settings
import os

app = FastAPI(title="YouTube Upload Backend")

# Lock down CORS using environment variable or safe local defaults
cors_origins = getattr(os.environ, "CORS_ORIGINS", "http://localhost:8000,http://localhost:5173").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(videos.router, prefix="/api/videos", tags=["videos"])
app.include_router(metadata.router, prefix="/api/metadata", tags=["metadata"])
app.include_router(upload.router, prefix="/api/upload", tags=["upload"])
app.include_router(settings.router, prefix="/api/settings", tags=["settings"])


@app.get("/")
def root():
    return {
        "message": "YouTube Upload Backend API is running",
        "health": "/health",
        "docs": "/docs",
    }

@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/ready")
def readiness_check():
    return {
        "status": "ready",
        "redis_url_configured": bool(app_settings.REDIS_URL),
        "supabase_url_configured": bool(app_settings.SUPABASE_URL),
    }
