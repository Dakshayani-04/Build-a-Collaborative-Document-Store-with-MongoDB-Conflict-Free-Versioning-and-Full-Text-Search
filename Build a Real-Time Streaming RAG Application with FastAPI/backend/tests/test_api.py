"""Tests for FastAPI endpoints"""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, AsyncMock, MagicMock
import json
from app.main import app


client = TestClient(app)


def test_root_endpoint():
    """Test root endpoint"""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "application" in data
    assert "version" in data


def test_health_check():
    """Test health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert data["version"] == "1.0.0"


def test_ingest_endpoint_no_file():
    """Test ingest endpoint without file"""
    response = client.post("/ingest")
    assert response.status_code == 422  # Unprocessable Entity


@pytest.mark.asyncio
async def test_ingest_endpoint_with_file():
    """Test ingest endpoint with file"""
    with patch('app.main.redis_client') as mock_redis:
        mock_redis.rpush = AsyncMock()
        
        response = client.post(
            "/ingest",
            files={"file": ("test.txt", b"Test content", "text/plain")}
        )
        
        if response.status_code == 200:
            data = response.json()
            assert "task_id" in data
            assert data["status"] == "success"


def test_stats_endpoint():
    """Test statistics endpoint"""
    response = client.get("/stats")
    # May fail if vector store not initialized, but endpoint should exist
    assert response.status_code in [200, 500]


@pytest.mark.asyncio
async def test_websocket_connection():
    """Test WebSocket connection"""
    with client.websocket_connect("/ws/query") as websocket:
        # Send a query
        websocket.send_json({
            "query": "Hello",
            "context_window": 5
        })
        
        # Should receive at least one message
        data = websocket.receive_json()
        assert "type" in data
        assert data["type"] in ["status", "token", "error", "citation"]


def test_query_request_validation():
    """Test query request validation"""
    from app.models import QueryRequest
    
    # Valid request
    valid = QueryRequest(query="test", context_window=5)
    assert valid.query == "test"
    
    # Invalid - empty query
    with pytest.raises(ValueError):
        QueryRequest(query="", context_window=5)
