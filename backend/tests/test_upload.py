import asyncio
import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from tests.conftest import MockSupabaseClient
from app.db.client import get_supabase_client
from app.workers.upload_worker import process_upload_worker_task, upload_execution_lock


# === Route tests ===

@pytest.fixture(autouse=True)
def _reset_upload_lock_between_tests():
    if upload_execution_lock.locked():
        upload_execution_lock.release()
    yield
    if upload_execution_lock.locked():
        upload_execution_lock.release()

@patch('app.api.routes.upload.process_upload_worker_task', new_callable=AsyncMock)
def test_trigger_upload_success(mock_task, test_client):
    mock_data = [{
        "id": "vid1",
        "drive_file_id": "drv1",
        "title": "Title",
        "status": "ready_to_upload",
        "youtube_video_id": None,
    }]
    app = test_client.app
    app.dependency_overrides[get_supabase_client] = lambda: MockSupabaseClient(data=mock_data)
    
    response = test_client.post("/api/upload/vid1")
    assert response.status_code == 200
    assert response.json()["message"] == "Upload initiated"
    assert response.json()["data"]["status"] == "queued"
    mock_task.assert_called_once()
    app.dependency_overrides = {}
def test_trigger_upload_conflict_when_global_upload_running(test_client):
    mock_data = [{
        "id": "vid1",
        "drive_file_id": "drv1",
        "title": "Title",
        "status": "ready_to_upload",
        "youtube_video_id": None,
    }]
    app = test_client.app
    app.dependency_overrides[get_supabase_client] = lambda: MockSupabaseClient(data=mock_data)

    asyncio.run(upload_execution_lock.acquire())
    try:
        response = test_client.post("/api/upload/vid1")
        assert response.status_code == 409
        assert response.json()["error"]["code"] == "conflict"
    finally:
        upload_execution_lock.release()
        app.dependency_overrides = {}




def test_trigger_upload_wrong_state(test_client):
    mock_data = [{"id": "vid1", "status": "uploaded", "youtube_video_id": None}]
    app = test_client.app
    app.dependency_overrides[get_supabase_client] = lambda: MockSupabaseClient(data=mock_data)
    
    response = test_client.post("/api/upload/vid1")
    assert response.status_code == 400
    app.dependency_overrides = {}


def test_idempotent_upload_blocks_duplicate(test_client):
    """If youtube_video_id already exists, return safe idempotent response."""
    mock_data = [{
        "id": "vid1",
        "status": "uploaded",
        "youtube_video_id": "yt_abc123",
    }]
    app = test_client.app
    app.dependency_overrides[get_supabase_client] = lambda: MockSupabaseClient(data=mock_data)
    
    response = test_client.post("/api/upload/vid1")
    assert response.status_code == 200
    assert response.json()["data"]["idempotent"] is True
    assert "already uploaded" in response.json()["message"]
    app.dependency_overrides = {}


def test_idempotent_upload_blocks_in_progress(test_client):
    """If status is 'uploading', return safe idempotent response."""
    mock_data = [{
        "id": "vid1",
        "status": "uploading",
        "youtube_video_id": None,
    }]
    app = test_client.app
    app.dependency_overrides[get_supabase_client] = lambda: MockSupabaseClient(data=mock_data)
    
    response = test_client.post("/api/upload/vid1")
    assert response.status_code == 200
    assert response.json()["data"]["idempotent"] is True
    assert "in progress" in response.json()["message"]
    app.dependency_overrides = {}


def test_cancel_upload_success(test_client):
    mock_data = [{
        "id": "vid1",
        "status": "uploading",
        "youtube_video_id": None,
    }]
    app = test_client.app
    app.dependency_overrides[get_supabase_client] = lambda: MockSupabaseClient(data=mock_data)

    response = test_client.post("/api/upload/vid1/cancel")
    assert response.status_code == 200
    assert response.json()["message"] == "Upload cancelled"
    assert response.json()["data"]["status"] == "cancelled"
    app.dependency_overrides = {}


def test_cancel_upload_wrong_state(test_client):
    mock_data = [{
        "id": "vid1",
        "status": "ready_to_upload",
        "youtube_video_id": None,
    }]
    app = test_client.app
    app.dependency_overrides[get_supabase_client] = lambda: MockSupabaseClient(data=mock_data)

    response = test_client.post("/api/upload/vid1/cancel")
    assert response.status_code == 400
    app.dependency_overrides = {}


# === Worker tests ===

@patch('app.workers.upload_worker.get_supabase_client')
@patch('app.workers.upload_worker.download_video_from_drive')
@patch('app.workers.upload_worker.get_default_upload_provider')
@patch('os.remove')
@patch('os.path.exists', return_value=True)
def test_worker_task_success(mock_exists, mock_remove, mock_get_provider, mock_download, mock_get_supabase):
    supabase = MockSupabaseClient(data=[{
        "id": "vid1", "status": "ready_to_upload", "youtube_video_id": None,
    }])
    mock_get_supabase.return_value = supabase
    provider = MagicMock()
    provider.upload.return_value = "yt_123"
    mock_get_provider.return_value = provider
    
    asyncio.run(process_upload_worker_task("vid1", "drv1", {"title": "Test"}))
    
    mock_download.assert_called_once()
    provider.upload.assert_called_once()
    # Should have stored youtube_video_id
    assert supabase._update_data["status"] == "uploaded"
    assert supabase._update_data["youtube_video_id"] == "yt_123"
    assert "upload_completed_at" in supabase._update_data
    # Temp file must be cleaned
    mock_remove.assert_called_once_with("/tmp/vid1.mp4")


@patch('app.workers.upload_worker.get_supabase_client')
@patch('app.workers.upload_worker.download_video_from_drive')
@patch('app.workers.upload_worker.get_default_upload_provider')
@patch('os.remove')
@patch('os.path.exists', return_value=True)
def test_worker_skips_if_already_uploaded(mock_exists, mock_remove, mock_get_provider, mock_download, mock_get_supabase):
    """Race-condition guard: if youtube_video_id already set, skip."""
    supabase = MockSupabaseClient(data=[{
        "id": "vid1", "status": "uploaded", "youtube_video_id": "yt_existing",
    }])
    mock_get_supabase.return_value = supabase
    provider = MagicMock()
    mock_get_provider.return_value = provider
    
    asyncio.run(process_upload_worker_task("vid1", "drv1", {"title": "Test"}))
    
    mock_download.assert_not_called()
    provider.upload.assert_not_called()


@patch('app.workers.upload_worker.get_supabase_client')
@patch('app.workers.upload_worker.download_video_from_drive', side_effect=Exception("Drive failure"))
@patch('app.workers.upload_worker.asyncio.sleep', new_callable=AsyncMock)
@patch('os.remove')
@patch('os.path.exists', return_value=True)
def test_temp_file_cleanup_on_failure(mock_exists, mock_remove, _mock_sleep, mock_download, mock_get_supabase):
    """Temp file must be deleted even when download fails."""
    supabase = MockSupabaseClient(data=[{
        "id": "vid1", "status": "ready_to_upload", "youtube_video_id": None,
    }])
    mock_get_supabase.return_value = supabase
    
    asyncio.run(process_upload_worker_task("vid1", "drv1", {"title": "Test"}))
    
    # Temp file MUST be cleaned up
    assert mock_remove.call_count >= 1
    mock_remove.assert_called_with("/tmp/vid1.mp4")
    assert supabase._update_data["status"] == "failed"
    assert "max_retries_exceeded" in supabase._update_data["last_error"]


@patch('app.workers.upload_worker.get_supabase_client')
@patch('app.workers.upload_worker.download_video_from_drive', side_effect=Exception("Drive failure"))
@patch('app.workers.upload_worker.asyncio.sleep', new_callable=AsyncMock)
@patch('os.remove')
@patch('os.path.exists', return_value=False)
def test_worker_task_failure_retries(mock_exists, mock_remove, mock_sleep, mock_download, mock_get_supabase):
    supabase = MockSupabaseClient(data=[{"id": "vid1", "status": "ready_to_upload", "youtube_video_id": None}])
    mock_get_supabase.return_value = supabase

    asyncio.run(process_upload_worker_task("vid1", "drv1", {"title": "Test"}))
    assert mock_sleep.await_count == 3
