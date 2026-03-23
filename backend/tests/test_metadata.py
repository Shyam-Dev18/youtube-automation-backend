import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient

def test_rewrite_metadata_success(test_client):
    mock_ai_response = {
        "title": "Optimized Output",
        "description": "Better Desc",
        "tags": ["seo", "test"]
    }
    
    with patch('app.api.routes.metadata.rewrite_video_metadata', return_value=mock_ai_response):
        response = test_client.post(
            "/api/metadata/rewrite",
            json={"title": "Raw Title", "description": "Raw Desc"}
        )
        assert response.status_code == 200
        assert response.json()["data"]["title"] == "Optimized Output"

def test_rewrite_metadata_empty_input(test_client):
    response = test_client.post(
        "/api/metadata/rewrite",
        json={"title": "  ", "description": ""}
    )
    assert response.status_code == 400
    assert "Must provide at least a valid title or description" in response.json()["error"]["message"]

def test_rewrite_metadata_ai_failure(test_client):
    with patch('app.api.routes.metadata.rewrite_video_metadata', side_effect=RuntimeError("AI Down")):
        response = test_client.post(
            "/api/metadata/rewrite",
            json={"title": "Raw Title", "description": "Raw Desc"}
        )
        assert response.status_code == 502
        assert "AI Down" in response.json()["error"]["message"]

def test_rewrite_metadata_malformed_json(test_client):
    with patch('app.api.routes.metadata.rewrite_video_metadata', side_effect=ValueError("AI returned malformed JSON")):
        response = test_client.post(
            "/api/metadata/rewrite",
            json={"title": "Raw Title", "description": "Raw Desc"}
        )
        assert response.status_code == 422
        assert "AI returned malformed JSON" in response.json()["error"]["message"]
