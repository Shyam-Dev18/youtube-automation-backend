import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.api.deps.auth import get_current_user

class MockSupabaseClient:
    def __init__(self, data=None, should_fail=False):
        self.data = data or []
        self._query_data = list(self.data)
        self.should_fail = should_fail
        self._update_data = None
        self._updates = []  # track all updates

    def table(self, name):
        self._query_data = list(self.data)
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

    def eq(self, col, val):
        self._query_data = [d for d in self._query_data if d.get(col) == val]
        return self

    def in_(self, col, vals):
        self._query_data = [d for d in self._query_data if d.get(col) in vals]
        return self

    def order(self, *args, **kwargs):
        return self

    def execute(self):
        if self.should_fail:
            raise Exception("Mocked database connection failure")
            
        if self._update_data is not None:
            for item in self._query_data:
                # Update the corresponding item in the main data list
                for real_item in self.data:
                    if real_item.get("id") == item.get("id"):
                        real_item.update(self._update_data)
                item.update(self._update_data)
                
        class Response:
            def __init__(self, data):
                self.data = data
        return Response(self._query_data)

@pytest.fixture
def test_client():
    app.dependency_overrides[get_current_user] = lambda: {"id": "test-user"}
    client = TestClient(app)
    yield client
    app.dependency_overrides = {}
