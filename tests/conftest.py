import pytest
from fastapi.testclient import TestClient
from app.main import app

class MockSupabaseClient:
    def __init__(self, data=None, should_fail=False):
        self.data = data or []
        self.should_fail = should_fail
        self._update_data = None
        self._updates = []  # track all updates

    def table(self, name):
        return self

    def select(self, *args, **kwargs):
        return self
    
    def insert(self, data):
        if isinstance(data, dict):
            self.data.append(data)
        return self
        
    def update(self, update_data):
        self._update_data = update_data
        self._updates.append(update_data)
        return self

    def eq(self, *args, **kwargs):
        if self._update_data is not None and self.data:
            self.data[0].update(self._update_data)
        return self

    def execute(self):
        if self.should_fail:
            raise Exception("Mocked database connection failure")
        class Response:
            def __init__(self, data):
                self.data = data
        return Response(self.data)

@pytest.fixture
def test_client():
    return TestClient(app)
