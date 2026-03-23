from fastapi import Depends, Header, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from supabase import Client

from app.core.config import settings
from app.db.client import get_supabase_client

security = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    x_api_key: str | None = Header(default=None),
    supabase: Client = Depends(get_supabase_client),
):
    """Validate Supabase Bearer token and return current user.

    This enforces API auth for all protected routes.
    """
    configured_api_key = (settings.BACKEND_API_KEY or "").strip()
    if configured_api_key:
        if x_api_key == configured_api_key:
            return {"id": "service-api-key", "auth_type": "api_key"}
        if x_api_key is not None and x_api_key != configured_api_key:
            raise HTTPException(status_code=403, detail="Invalid API key")

    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Authentication required")

    token = credentials.credentials
    try:
        user_response = supabase.auth.get_user(token)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    user = getattr(user_response, "user", None)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    return user
