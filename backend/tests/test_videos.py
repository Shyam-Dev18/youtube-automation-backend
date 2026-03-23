from app.main import app
from app.db.client import get_supabase_client
from tests.conftest import MockSupabaseClient


class CreatedAtOnlyOrderSupabaseClient(MockSupabaseClient):
    def order(self, col, *args, **kwargs):
        if col != "created_at":
            raise Exception(f"Unexpected order column: {col}")
        return self

def test_health_check(test_client):
    response = test_client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["status"] == "ok"


def test_readiness_check(test_client):
    response = test_client.get("/ready")
    assert response.status_code in (200, 503)
    data = response.json()
    assert data["success"] is True
    assert "dependencies" in data["data"]

def test_list_videos_success(test_client):
    mock_data = [
        {
            "id": "123e4567-e89b-12d3-a456-426614174000",
            "drive_file_id": "drv1",
            "title": "Test Video",
            "description": "Desc",
            "tags": ["test"],
            "status": "pending_review",
            "created_at": "2023-01-01T00:00:00Z",
            "updated_at": "2023-01-01T00:00:00Z"
        }
    ]
    app.dependency_overrides[get_supabase_client] = lambda: CreatedAtOnlyOrderSupabaseClient(data=mock_data)
    
    response = test_client.get("/api/videos/?status=pending_review")
    assert response.status_code == 200
    payload = response.json()
    assert payload["success"] is True
    data = payload["data"]
    assert len(data) == 1
    assert data[0]["id"] == "123e4567-e89b-12d3-a456-426614174000"
    assert data[0]["title"] == "Test Video"
    assert payload["meta"]["count"] == 1
    
    # Clean up overrides
    app.dependency_overrides = {}

def test_list_videos_empty(test_client):
    app.dependency_overrides[get_supabase_client] = lambda: MockSupabaseClient(data=[])
    
    response = test_client.get("/api/videos/")
    assert response.status_code == 200
    assert response.json()["data"] == []
    
    app.dependency_overrides = {}


def test_list_videos_created_at_only_ordering(test_client):
    mock_data = [
        {
            "id": "123e4567-e89b-12d3-a456-426614174000",
            "drive_file_id": "drv1",
            "title": "Test Video",
            "description": "Desc",
            "tags": ["test"],
            "status": "pending_review",
            "created_at": "2023-01-01T00:00:00Z",
        }
    ]
    app.dependency_overrides[get_supabase_client] = lambda: CreatedAtOnlyOrderSupabaseClient(data=mock_data)

    response = test_client.get("/api/videos/")
    assert response.status_code == 200
    assert len(response.json()["data"]) == 1
    assert response.json()["data"][0]["id"] == "123e4567-e89b-12d3-a456-426614174000"

    app.dependency_overrides = {}


def test_list_videos_db_failure(test_client):
    app.dependency_overrides[get_supabase_client] = lambda: MockSupabaseClient(should_fail=True)
    
    response = test_client.get("/api/videos/")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "dependency_unavailable"
    
    app.dependency_overrides = {}

def test_update_video_metadata_success(test_client):
    mock_data = [{
        "id": "123e4567-e89b-12d3-a456-426614174000",
        "drive_file_id": "drv1",
        "title": "Old Title",
        "description": "Old Desc",
        "tags": ["old"],
        "status": "pending_review",
        "created_at": "2023-01-01T00:00:00Z",
        "updated_at": "2023-01-01T00:00:00Z"
    }]
    app.dependency_overrides[get_supabase_client] = lambda: MockSupabaseClient(data=mock_data)
    
    response = test_client.patch(
        "/api/videos/123e4567-e89b-12d3-a456-426614174000",
        json={"title": "New Title", "tags": ["new", "tags"]}
    )
    assert response.status_code == 200
    assert response.json()["data"]["title"] == "New Title"
    assert response.json()["data"]["tags"] == ["new", "tags"]
    
    app.dependency_overrides = {}

def test_update_video_metadata_not_found(test_client):
    app.dependency_overrides[get_supabase_client] = lambda: MockSupabaseClient(data=[])
    
    response = test_client.patch(
        "/api/videos/123e4567-e89b-12d3-a456-426614174000",
        json={"title": "New Title"}
    )
    assert response.status_code == 404
    
    app.dependency_overrides = {}

def test_update_video_metadata_validation_fail(test_client):
    app.dependency_overrides[get_supabase_client] = lambda: MockSupabaseClient(data=[])
    
    response = test_client.patch(
        "/api/videos/123e4567-e89b-12d3-a456-426614174000",
        json={"title": "A" * 101}
    )
    assert response.status_code == 422
    assert "100 characters" in str(response.json())
    
    response = test_client.patch(
        "/api/videos/123e4567-e89b-12d3-a456-426614174000",
        json={"tags": ["A" * 501]}
    )
    assert response.status_code == 422
    assert "500 characters" in str(response.json())
    
    app.dependency_overrides = {}

def test_update_video_metadata_empty_update(test_client):
    app.dependency_overrides[get_supabase_client] = lambda: MockSupabaseClient(data=[])
    
    response = test_client.patch(
        "/api/videos/123e4567-e89b-12d3-a456-426614174000",
        json={}
    )
    assert response.status_code == 400
    
    app.dependency_overrides = {}
