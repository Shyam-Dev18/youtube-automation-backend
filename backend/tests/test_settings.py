import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.db.client import get_supabase_client
from app.main import app
from tests.conftest import MockSupabaseClient


@pytest.fixture(autouse=True)
def use_temp_settings_store(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "SETTINGS_STORE_PATH", str(tmp_path / "settings.json"))


def test_settings_get_defaults_with_auth_override(test_client):
    response = test_client.get("/api/settings/")
    assert response.status_code == 200
    payload = response.json()["data"]
    assert "auto_upload_enabled" in payload
    assert "auto_upload_interval_seconds" in payload
    assert "video_privacy" in payload
    assert "rate_limit_upload_per_minute" in payload


def test_settings_put_updates_values_with_auth_override(test_client):
    response = test_client.put(
        "/api/settings/",
        json={
            "auto_upload_enabled": True,
            "auto_upload_interval_seconds": 600,
            "video_privacy": "unlisted",
            "default_extra_tags": "a,b",
        },
    )
    assert response.status_code == 200
    body = response.json()["data"]
    assert body["auto_upload_enabled"] is True
    assert body["auto_upload_interval_seconds"] == 600
    assert body["video_privacy"] == "unlisted"
    assert body["default_extra_tags"] == "a,b"


def test_settings_reject_invalid_interval(test_client):
    response = test_client.put(
        "/api/settings/",
        json={"auto_upload_interval_seconds": 10},
    )
    assert response.status_code == 422


def test_api_key_auth_allows_backend_client(monkeypatch):
    monkeypatch.setattr(settings, "BACKEND_API_KEY", "secret123")
    app.dependency_overrides[get_supabase_client] = lambda: MockSupabaseClient(data=[])

    client = TestClient(app)
    response = client.post(
        "/api/upload/vid1",
        headers={"X-API-Key": "secret123"},
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "resource_not_found"

    app.dependency_overrides = {}
    monkeypatch.setattr(settings, "BACKEND_API_KEY", "")


def test_api_key_auth_rejects_invalid_key(monkeypatch):
    monkeypatch.setattr(settings, "BACKEND_API_KEY", "secret123")
    app.dependency_overrides[get_supabase_client] = lambda: MockSupabaseClient(data=[])

    client = TestClient(app)
    response = client.post(
        "/api/upload/vid1",
        headers={"X-API-Key": "wrong"},
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "auth_invalid"

    app.dependency_overrides = {}
    monkeypatch.setattr(settings, "BACKEND_API_KEY", "")
