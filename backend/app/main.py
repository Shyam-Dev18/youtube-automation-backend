import os
import uuid

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from redis import Redis

from app.api.response import build_error_payload, success_response
from app.api.routes import videos, metadata, upload, settings
from app.core.config import settings as app_settings
from app.db.client import get_supabase_client

app = FastAPI(title="YouTube Upload Backend")

# Lock down CORS using environment variable or safe local defaults
cors_origins = [
    origin.strip()
    for origin in os.environ.get(
        "CORS_ORIGINS", "http://localhost:8000,http://localhost:5173"
    ).split(",")
    if origin.strip()
]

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


@app.middleware("http")
async def request_context_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    request.state.request_id = request_id

    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@app.exception_handler(RequestValidationError)
async def request_validation_exception_handler(request: Request, exc: RequestValidationError):
    serialized_errors = []
    for item in exc.errors():
        normalized = dict(item)
        ctx = normalized.get("ctx")
        if isinstance(ctx, dict) and "error" in ctx:
            ctx = dict(ctx)
            ctx["error"] = str(ctx["error"])
            normalized["ctx"] = ctx
        serialized_errors.append(normalized)

    return JSONResponse(
        status_code=422,
        content=build_error_payload(
            code="validation_failed",
            message="Request validation failed",
            details=serialized_errors,
            request_id=getattr(request.state, "request_id", None),
        ),
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    detail = exc.detail if isinstance(exc.detail, dict) else {}
    message = detail.get("message") if detail else None
    code = detail.get("code") if detail else None
    details = detail.get("details") if detail else None

    if not code:
        code = "http_error"
    if not message:
        message = str(exc.detail) if exc.detail else "Request failed"

    return JSONResponse(
        status_code=exc.status_code,
        content=build_error_payload(
            code=code,
            message=message,
            details=details,
            request_id=getattr(request.state, "request_id", None),
        ),
        headers=exc.headers,
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, _exc: Exception):
    return JSONResponse(
        status_code=500,
        content=build_error_payload(
            code="internal_error",
            message="Internal server error",
            details=None,
            request_id=getattr(request.state, "request_id", None),
        ),
    )


def _probe_supabase() -> dict:
    if not app_settings.SUPABASE_URL or not app_settings.SUPABASE_KEY:
        return {"configured": False, "ok": False}
    try:
        client = get_supabase_client()
        client.table("videos").select("id").limit(1).execute()
        return {"configured": True, "ok": True}
    except Exception:
        return {"configured": True, "ok": False}


def _probe_redis() -> dict:
    if not app_settings.REDIS_URL:
        return {"configured": False, "ok": False}
    try:
        client = Redis.from_url(
            app_settings.REDIS_URL,
            socket_connect_timeout=app_settings.READINESS_TIMEOUT_SECONDS,
            socket_timeout=app_settings.READINESS_TIMEOUT_SECONDS,
        )
        ok = bool(client.ping())
        return {"configured": True, "ok": ok}
    except Exception:
        return {"configured": True, "ok": False}


@app.get("/")
def root():
    return success_response(
        data={
            "service": "YouTube Upload Backend API",
            "health": "/health",
            "ready": "/ready",
            "docs": "/docs",
        },
        message="Service is running",
    )

@app.get("/health")
def health_check():
    return success_response(data={"status": "ok"}, message="Healthy")


@app.get("/ready")
def readiness_check():
    redis_state = _probe_redis()
    supabase_state = _probe_supabase()
    ready = redis_state["ok"] and supabase_state["ok"]

    status_code = 200 if ready else 503
    payload = success_response(
        data={
            "status": "ready" if ready else "degraded",
            "dependencies": {
                "redis": redis_state,
                "supabase": supabase_state,
            },
        },
        message="Readiness check complete",
    )
    return JSONResponse(status_code=status_code, content=payload)
