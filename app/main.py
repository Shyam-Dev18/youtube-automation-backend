from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.api.routes import videos, metadata, upload
import os

app = FastAPI(title="YouTube Upload Backend")

app.include_router(videos.router, prefix="/api/videos", tags=["videos"])
app.include_router(metadata.router, prefix="/api/metadata", tags=["metadata"])
app.include_router(upload.router, prefix="/api/upload", tags=["upload"])

@app.get("/health")
def health_check():
    return {"status": "ok"}

# Mount static files safely
os.makedirs("static", exist_ok=True)
app.mount("/", StaticFiles(directory="static", html=True), name="static")
