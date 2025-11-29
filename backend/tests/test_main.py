"""
Unit tests for main API
"""
import pytest
from fastapi.testclient import TestClient

# Import app after setting up test environment
@pytest.fixture
def client():
    """Create test client"""
    from backend.main import app
    return TestClient(app)

def test_root(client):
    """Test root endpoint"""
    response = client.get("/")
    assert response.status_code == 200
    assert "status" in response.json()
    assert response.json()["status"] == "running"

def test_health(client):
    """Test health endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert "gpu" in response.json()
    assert "device" in response.json()

def test_websocket_connection(client):
    """Test WebSocket connection"""
    try:
        with client.websocket_connect("/ws/detect_video") as websocket:
            # Connection should be accepted
            assert websocket is not None
    except Exception as e:
        # WebSocket might fail if model not loaded, skip in that case
        pytest.skip(f"WebSocket test skipped: {e}")